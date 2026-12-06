from .models import WishlistItem


def wishlist_count(request):
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(user=request.user)

        return {
            "wishlist_count": wishlist_items.count(),
            "wishlist_product_ids": list(
                wishlist_items.values_list("product_id", flat=True)
            ),
        }

    return {
        "wishlist_count": 0,
        "wishlist_product_ids": [],
    }
