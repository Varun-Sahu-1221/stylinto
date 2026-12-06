from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import (
    F,
    Case,
    When,
    Value,
    DecimalField,
    ExpressionWrapper,
    OuterRef,
    Subquery,
)
from decimal import Decimal, InvalidOperation
from .models import (
    Product,
    ProductType,
    ContactMessage,
    Promotion,
    NewsletterSubscriber,
)
from django.http import JsonResponse
from django.urls import reverse


def home(request):
    available_products = Product.objects.filter(available=True).select_related(
        "category"
    )

    # Select 8 random featured products
    featured_products = list(available_products.order_by("?")[:8])

    # Exclude featured products and select 4 different random products
    featured_ids = [product.id for product in featured_products]

    our_products = available_products.exclude(id__in=featured_ids).order_by("?")[:4]

    promotions = (
        Promotion.objects.filter(active=True)
        .prefetch_related("products")
        .order_by("name")
    )

    return render(
        request,
        "store/home.html",
        {
            "featured_products": featured_products,
            "our_products": our_products,
            "promotions": promotions,
        },
    )


def about(request):
    return render(request, "pages/about.html")


def faq(request):
    return render(request, "pages/faq.html")


def contact(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        telephone = request.POST.get("telephone", "").strip()
        subject = request.POST.get("subject", "Something else")
        order_number = request.POST.get("order", "").strip()
        message = request.POST.get("message", "").strip()
        consent = request.POST.get("consent") == "1"

        if not name or not email or not message:
            messages.error(request, "Please fill in all required fields.")

        elif not consent:
            messages.error(
                request, "Please agree to the consent statement before submitting."
            )

        else:
            ContactMessage.objects.create(
                name=name,
                email=email,
                telephone=telephone,
                subject=subject,
                order_number=order_number,
                message=message,
                consent=consent,
            )

            messages.success(request, "Thanks — your message is with our team.")

            return redirect("contact")

    return render(request, "pages/contact.html")


def product(request):

    products = Product.objects.filter(available=True, stock__gt=0).select_related(
        "category", "product_type"
    )

    # Category filter
    category_slug = request.GET.get("category", "").strip()

    if category_slug:
        products = products.filter(category__slug=category_slug)

    # Promotion filter
    promotion_id = request.GET.get("promotion", "").strip()

    if promotion_id.isdigit():
        products = products.filter(
            promotions__id=int(promotion_id), promotions__active=True
        )

    # Search filter
    search_query = request.GET.get("search", "").strip()

    if search_query:
        products = products.filter(name__icontains=search_query)

    # Get the first active promotion for each product
    active_promotion = Promotion.objects.filter(
        products=OuterRef("pk"), active=True
    ).order_by("name")

    # Calculate final price consistently
    products = products.annotate(
        active_discount=Subquery(active_promotion.values("discount_percentage")[:1])
    ).annotate(
        calculated_final_price=Case(
            When(
                active_discount__isnull=False,
                then=ExpressionWrapper(
                    F("price") * (Value(100) - F("active_discount")) / Value(100),
                    output_field=DecimalField(max_digits=10, decimal_places=2),
                ),
            ),
            When(discount_price__isnull=False, then=F("discount_price")),
            default=F("price"),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        )
    )

    # Minimum price filter
    min_price = request.GET.get("min", "").strip()

    if min_price:
        try:
            min_value = Decimal(min_price)

            if min_value >= 0:
                products = products.filter(calculated_final_price__gte=min_value)

        except InvalidOperation:
            min_price = ""

    # Maximum price filter
    max_price = request.GET.get("max", "").strip()

    if max_price:
        try:
            max_value = Decimal(max_price)

            if max_value >= 0:
                products = products.filter(calculated_final_price__lte=max_value)

        except InvalidOperation:
            max_price = ""

    # Get product types available in the current filtered listing
    product_types = (
        ProductType.objects.filter(products__in=products)
        .distinct()
        .order_by("name")[:6]
    )

    # Product type filter
    product_type_id = request.GET.get("product_type", "").strip()

    if product_type_id.isdigit():
        products = products.filter(product_type_id=int(product_type_id))
    else:
        product_type_id = ""

    # Sorting
    sort_by = request.GET.get("sort", "default")

    sort_options = {
        "name_asc": "name",
        "name_desc": "-name",
        "price_asc": "calculated_final_price",
        "price_desc": "-calculated_final_price",
    }

    if sort_by in sort_options:
        products = products.order_by(sort_options[sort_by])
    else:
        products = products.order_by("-created_at")

    return render(
        request,
        "store/product.html",
        {
            "products": products,
            "product_types": product_types,
            "product_type_id": product_type_id,
            "category_slug": category_slug,
            "promotion_id": promotion_id,
            "search_query": search_query,
            "min_price": min_price,
            "max_price": max_price,
            "sort_by": sort_by,
        },
    )


def size_guide(request):
    return render(request, "pages/size_guide.html")


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, available=True)

    return render(request, "store/product_detail.html", {"product": product})


def subscribe_newsletter(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()

        if not email:
            messages.error(request, "Please enter your email address.")

        else:
            from django.core.validators import validate_email
            from django.core.exceptions import ValidationError

            try:
                validate_email(email)

                subscriber, created = NewsletterSubscriber.objects.get_or_create(
                    email=email
                )

                if created:
                    messages.success(request, "Thank you for subscribing.")
                elif not subscriber.is_active:
                    subscriber.is_active = True
                    subscriber.save(update_fields=["is_active"])
                    messages.success(
                        request, "Your newsletter subscription has been reactivated."
                    )
                else:
                    messages.info(
                        request, "You're already subscribed to our newsletter."
                    )

            except ValidationError:
                messages.error(request, "Please enter a valid email address.")

        return redirect(f"{request.META.get('HTTP_REFERER', '/')}#newsletter")

    return redirect("home")


def wishlist_products(request):
    product_ids = request.GET.getlist("ids[]")

    products = (
        Product.objects.filter(id__in=product_ids, available=True)
        .select_related("category", "product_type")
        .prefetch_related("gallery_images")
    )

    data = []

    for product in products:
        data.append(
            {
                "id": product.id,
                "name": product.name,
                "price": str(product.final_price),
                "original_price": str(product.price),
                "slug": product.slug,
                "image": product.image.url if product.image else "",
                "category": product.category.name if product.category else "",
                "product_type": (
                    product.product_type.name if product.product_type else ""
                ),
                "detail_url": reverse("product_detail", args=[product.slug]),
                "cart_url": reverse("add_to_cart", args=[product.id]),
            }
        )

    return JsonResponse({"products": data})
