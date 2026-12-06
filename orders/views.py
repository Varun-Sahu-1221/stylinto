from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from store.models import Product
from .cart import Cart
from .models import Order, OrderItem

COUNTRIES = {
    "1": "India",
    "2": "United Kingdom",
    "3": "United States",
    "4": "Japan",
    "5": "Malaysia",
}

STATES = {
    "3513": "Gujarat",
    "3514": "Manchester",
    "3515": "New Jersey",
    "3516": "Tokyo",
    "3517": "Johor",
}


def cart(request):
    cart = Cart(request)

    return render(request, "orders/cart.html", {"cart": cart})


def checkout(request):
    cart = Cart(request)

    if len(cart) == 0:
        return redirect("cart")

    if request.method == "POST":

        # Validate required billing fields.
        required_fields = [
            "firstname",
            "lastname",
            "email",
            "telephone",
            "address_1",
            "city",
            "postcode",
            "country_id",
            "zone_id",
        ]

        for field in required_fields:
            if not request.POST.get(field, "").strip():
                return render(
                    request,
                    "orders/checkout.html",
                    {
                        "cart": cart,
                        "checkout_error": (
                            "Please complete all required billing details."
                        ),
                    },
                )

        # Validate privacy policy and terms.
        if not request.POST.get("agree") or not request.POST.get("terms_agree"):
            return render(
                request,
                "orders/checkout.html",
                {
                    "cart": cart,
                    "checkout_error": ("Please accept the privacy policy and terms."),
                },
            )

        # Billing address.
        billing_address = request.POST.get("address_1", "").strip()

        address_2 = request.POST.get("address_2", "").strip()

        if address_2:
            billing_address += ", " + address_2

        country = COUNTRIES.get(request.POST.get("country_id"), "India")

        state = STATES.get(request.POST.get("zone_id"), request.POST.get("zone_id", ""))

        # Determine delivery address.
        if "shipping_address" in request.POST:

            shipping_address = billing_address
            shipping_city = request.POST.get("city", "").strip()
            shipping_state = state
            shipping_postcode = request.POST.get("postcode", "").strip()
            shipping_country = country

        else:

            shipping_address = request.POST.get("shipping_address_1", "").strip()

            shipping_address_2 = request.POST.get("shipping_address_2", "").strip()

            if shipping_address_2:
                shipping_address += ", " + shipping_address_2

            shipping_city = request.POST.get("shipping_city", "").strip()

            shipping_state = STATES.get(
                request.POST.get("shipping_zone_id"),
                request.POST.get("shipping_zone_id", ""),
            )

            shipping_postcode = request.POST.get("shipping_postcode", "").strip()

            shipping_country = COUNTRIES.get(
                request.POST.get("shipping_country_id"), ""
            )

            if not all(
                [
                    shipping_address,
                    shipping_city,
                    shipping_state,
                    shipping_postcode,
                    shipping_country,
                ]
            ):
                return render(
                    request,
                    "orders/checkout.html",
                    {
                        "cart": cart,
                        "checkout_error": (
                            "Please complete all required delivery details."
                        ),
                    },
                )

        # Calculate shipping charges.
        shipping_method = request.POST.get("shipping_method")

        if shipping_method == "flat.flat":
            shipping_charge = Decimal("0.00")

        elif shipping_method == "express.express":
            shipping_charge = Decimal("750.00")

        else:
            return render(
                request,
                "orders/checkout.html",
                {
                    "cart": cart,
                    "checkout_error": ("Please select a valid delivery method."),
                },
            )

        # Only Cash on Delivery is currently supported.
        if request.POST.get("payment_method") != "cod":
            return render(
                request,
                "orders/checkout.html",
                {"cart": cart, "checkout_error": ("Please select Cash on Delivery.")},
            )

        # Create order and order items in one transaction.
        with transaction.atomic():

            products = list(
                Product.objects.select_for_update().filter(
                    id__in=cart.cart.keys(), available=True
                )
            )

            if len(products) != len(cart.cart):
                return render(
                    request,
                    "orders/checkout.html",
                    {
                        "cart": cart,
                        "checkout_error": (
                            "One or more products are no longer available."
                        ),
                    },
                )

            order_items = []
            subtotal = Decimal("0.00")

            for product in products:

                quantity = cart.cart[str(product.id)]["quantity"]

                if quantity < 1 or quantity > product.stock:
                    return render(
                        request,
                        "orders/checkout.html",
                        {
                            "cart": cart,
                            "checkout_error": (
                                f"Insufficient stock for {product.name}. "
                                "Please update your cart."
                            ),
                        },
                    )

                price = product.final_price

                subtotal += price * quantity

                order_items.append(
                    {
                        "product": product,
                        "quantity": quantity,
                        "price": price,
                    }
                )

            total_amount = subtotal + shipping_charge

            # Save order.
            order = Order.objects.create(
                user=(request.user if request.user.is_authenticated else None),
                first_name=request.POST.get("firstname").strip(),
                last_name=request.POST.get("lastname").strip(),
                email=request.POST.get("email").strip(),
                phone=request.POST.get("telephone").strip(),
                address=billing_address,
                city=request.POST.get("city").strip(),
                state=state,
                postcode=request.POST.get("postcode").strip(),
                country=country,
                shipping_address=shipping_address,
                shipping_city=shipping_city,
                shipping_state=shipping_state,
                shipping_postcode=shipping_postcode,
                shipping_country=shipping_country,
                total_amount=total_amount,
            )

            # Save individual order items and reduce stock.
            for item in order_items:

                OrderItem.objects.create(
                    order=order,
                    product=item["product"],
                    product_name=item["product"].name,
                    price=item["price"],
                    quantity=item["quantity"],
                )

                item["product"].stock -= item["quantity"]

                item["product"].save(update_fields=["stock"])

        # Clear cart after successful order creation.
        cart.cart.clear()
        cart.save()

        # Remember this order in the customer's session.
        request.session["last_order_id"] = order.id

        # Redirect to the original order confirmation page.
        return redirect("order_confirmation", order_id=order.id)

    return render(request, "orders/checkout.html", {"cart": cart})


def order_confirmation(request, order_id):

    order = get_object_or_404(Order, id=order_id)

    # Only allow access to the order placed in this session.
    if request.session.get("last_order_id") != order.id:
        return redirect("home")

    # Calculate subtotal from saved order items.
    subtotal = sum(
        (item.get_total_price() for item in order.items.all()), Decimal("0.00")
    )

    # Calculate shipping charge.
    shipping_charge = order.total_amount - subtotal

    if shipping_charge == Decimal("0.00"):
        shipping_method_name = "Flat Rate — Standard Delivery"
    else:
        shipping_method_name = "Express Delivery"

    return render(
        request,
        "orders/order_confirmation.html",
        {
            "order": order,
            "subtotal": subtotal,
            "shipping_charge": shipping_charge,
            "shipping_method_name": shipping_method_name,
        },
    )


def add_to_cart(request, product_id):

    cart = Cart(request)

    product = get_object_or_404(Product, id=product_id, available=True)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        quantity = 1

    current_quantity = cart.cart.get(str(product.id), {}).get("quantity", 0)

    if current_quantity + quantity > product.stock:
        quantity = product.stock - current_quantity

    if quantity > 0:
        cart.add(product=product, quantity=quantity)

    return redirect("cart")


def remove_from_cart(request, product_id):

    cart = Cart(request)

    product = get_object_or_404(Product, id=product_id)

    cart.remove(product)

    return redirect("cart")
