from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from accounts.forms import CustomerRegistrationForm
from .models import WishlistItem
from django.shortcuts import get_object_or_404
from store.models import Product


@login_required
def account(request):
    from orders.models import Order

    user_orders = Order.objects.filter(user=request.user).order_by("-created_at")

    wishlist_count = WishlistItem.objects.filter(user=request.user).count()

    return render(
        request,
        "accounts/account.html",
        {
            "orders": user_orders,
            "wishlist_count": wishlist_count,
        },
    )


def wishlist(request):
    return render(request, "accounts/wishlist.html")


@login_required
def remove_from_wishlist(request, product_id):
    if request.method == "POST":
        WishlistItem.objects.filter(user=request.user, product_id=product_id).delete()

        messages.success(request, "Product removed from your wishlist.")

    return redirect("wishlist")


@login_required
def add_to_wishlist(request, product_id):
    if request.method == "POST":
        product = get_object_or_404(Product, id=product_id)

        wishlist_item = WishlistItem.objects.filter(user=request.user, product=product)

        if wishlist_item.exists():
            wishlist_item.delete()
            messages.success(request, "Product removed from your wishlist.")
        else:
            WishlistItem.objects.create(user=request.user, product=product)
            messages.success(request, "Product added to your wishlist.")

    return redirect(request.META.get("HTTP_REFERER", "product"))


def login_view(request):
    from django.contrib.auth.models import User

    if request.user.is_authenticated:
        return redirect("account")

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        matching_users = User.objects.filter(email__iexact=email)

        if matching_users.count() == 1:
            user = authenticate(
                request, username=matching_users.first().username, password=password
            )

            if user is not None:
                login(request, user)

                next_url = request.POST.get("next") or request.GET.get("next")

                if (
                    next_url
                    and next_url.startswith("/")
                    and not next_url.startswith("//")
                ):
                    return redirect(next_url)

                return redirect("account")

        messages.error(request, "Invalid email address or password.")

    return render(
        request,
        "accounts/login.html",
        {
            "next": request.GET.get("next", ""),
        },
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("account")

    form = CustomerRegistrationForm(request.POST or None)

    if request.method == "POST":
        if form.is_valid():
            if request.POST.get("agree") != "1":
                messages.error(
                    request,
                    "You must agree to the Privacy Policy to create an account.",
                )
            else:
                user = form.save()
                messages.success(
                    request,
                    "Your account has been created successfully! Please log in.",
                )
                return redirect("login")

    return render(
        request,
        "accounts/register.html",
        {
            "form": form,
        },
    )
