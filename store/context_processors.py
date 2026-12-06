from .models import Category


def available_categories(request):
    categories = (
        Category.objects.filter(products__available=True, products__stock__gt=0)
        .distinct()
        .order_by("name")
    )

    cart_items = request.session.get("cart", {})

    cart_item_count = sum(int(item.get("quantity", 0)) for item in cart_items.values())

    return {
        "available_categories": categories,
        "cart_item_count": cart_item_count,
    }
