from django.db import models
from django.utils.text import slugify
from decimal import Decimal


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ProductType(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="product_types"
    )
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name"]
        unique_together = ("category", "name")

    def __str__(self):
        return f"{self.category.name} - {self.name}"


class Product(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name="products"
    )
    product_type = models.ForeignKey(
        ProductType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    image = models.ImageField(upload_to="products/")
    stock = models.PositiveIntegerField(default=0)
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def final_price(self):
        active_promotion = next(
            (promotion for promotion in self.promotions.all() if promotion.active), None
        )

        if active_promotion:
            discount = Decimal(active_promotion.discount_percentage)
            return self.price * (Decimal("100") - discount) / Decimal("100")

        return self.discount_price if self.discount_price is not None else self.price

    class Meta:
        ordering = ["-created_at"]


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="gallery_images"
    )
    image = models.ImageField(upload_to="products/gallery/")
    alt_text = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.product.name}"


class ContactMessage(models.Model):
    SUBJECT_CHOICES = [
        ("An order", "An order"),
        ("Returns & exchanges", "Returns & exchanges"),
        ("Sizing & fit", "Sizing & fit"),
        ("Stores & stock", "Stores & stock"),
        ("Something else", "Something else"),
    ]

    name = models.CharField(max_length=150)
    email = models.EmailField()
    telephone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(
        max_length=50, choices=SUBJECT_CHOICES, default="Something else"
    )
    order_number = models.CharField(max_length=50, blank=True)
    message = models.TextField()
    consent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.subject}"

    class Meta:
        ordering = ["-created_at"]


class Promotion(models.Model):
    name = models.CharField(max_length=100, unique=True)

    products = models.ManyToManyField(Product, related_name="promotions", blank=True)

    discount_percentage = models.PositiveIntegerField(default=25)

    active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.email

    class Meta:
        ordering = ["-subscribed_at"]


class Wishlist(models.Model):
    session_key = models.CharField(max_length=40, db_index=True)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="wishlist_items"
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("session_key", "product")
        ordering = ["-added_at"]

    def __str__(self):
        return f"{self.product.name} - {self.session_key}"
