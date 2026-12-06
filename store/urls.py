from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("faq/", views.faq, name="faq"),
    path("contact/", views.contact, name="contact"),
    path("product/", views.product, name="product"),
    path("size-guide/", views.size_guide, name="size_guide"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path(
        "newsletter/subscribe/", views.subscribe_newsletter, name="subscribe_newsletter"
    ),
    path("wishlist-products/", views.wishlist_products, name="wishlist_products"),
]
