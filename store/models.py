import uuid
from django.conf import settings
from django.db import models
from django.utils.text import slugify

DEFAULT_SETTINGS = {
    "site_name": "AuraNest", "tagline": "A softer place to land.",
    "announcement": "A little something for your home — enjoy complimentary shipping over ₹4,999.",
    "hero_title": "A home that feels\nlike coming home.",
    "hero_description": "Thoughtfully chosen pieces for slow mornings, long conversations, and all the little moments in between.",
    "hero_image": "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=2200&q=90",
    "hero_cta": "Explore the collection", "hero_link": "/shop",
    "primary_color": "#A67C2E", "accent_color": "#E8C87E", "background_color": "#F5EBDD",
    "footer_note": "Made for the way you live.", "contact_email": "hello@auranest.in",
    "delivery_fee": 199, "free_shipping_threshold": 4999,
    "logo_url": "", "favicon_url": "", "font_family": "DM Sans",
    "navigation_links": [{"label": "Shop", "url": "/shop"}, {"label": "Categories", "url": "/categories"}, {"label": "Our Story", "url": "/about"}, {"label": "Contact Us", "url": "/contact"}],
    "footer_links": [{"label": "Contact us", "url": "/contact"}, {"label": "Track an order", "url": "/track-order"}, {"label": "My account", "url": "/account"}, {"label": "Privacy", "url": "/privacy"}, {"label": "Terms", "url": "/terms"}],
    "social_links": {"instagram": "", "facebook": "", "pinterest": "", "youtube": ""},
    "whatsapp_phone": "",
    "home_sections": ["categories", "featured", "bestsellers", "new_arrivals", "offers", "story", "benefits"],
    "home_categories_title": "A little room to explore",
    "home_featured_title": "Objects for the everyday",
    "home_bestsellers_title": "The much-loved pieces",
    "home_new_arrivals_title": "Just found their way here",
    "offer_title": "A little something for your home.",
    "offer_description": "Find a thoughtful detail for every room, and make the everyday feel special.",
    "offer_image": "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=1400&q=85",
    "offer_cta": "Explore the collection",
    "offer_link": "/shop",
    "home_story_image": "https://images.unsplash.com/photo-1616486029423-aaa4789e8c9a?auto=format&fit=crop&w=1200&q=85",
    "home_story_title": "Pieces with a little more soul.",
    "home_story_description": "Good design doesn’t ask for attention. It earns a place in your everyday — made thoughtfully, chosen to last, and loved a little more each day.",
    "home_benefits": [
        {"title": "A little care, all the way home", "caption": "Complimentary delivery over ₹4,999"},
        {"title": "Made to be kept", "caption": "Considered pieces, chosen for lasting"},
        {"title": "Here when you need us", "caption": "A real person, just a note away"},
    ],
}

class SiteSettings(models.Model):
    data = models.JSONField(default=dict)
    draft_data = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    logo = models.ImageField(upload_to="site/", blank=True, null=True)

    @classmethod
    def current(cls):
        record, _ = cls.objects.get_or_create(pk=1, defaults={"data": DEFAULT_SETTINGS})
        return record

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.URLField(max_length=1000, blank=True)
    position = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ["position", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Product(models.Model):
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    category = models.ForeignKey(Category, related_name="products", on_delete=models.PROTECT)
    description = models.TextField()
    image = models.URLField(max_length=1000)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    compare_at_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_bestseller = models.BooleanField(default=False)
    is_new_arrival = models.BooleanField(default=False)
    badge = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class SitePage(models.Model):
    PAGE_CHOICES = [(key, key.title()) for key in ["about", "privacy", "terms"]]
    slug = models.SlugField(max_length=40, choices=PAGE_CHOICES, unique=True)
    title = models.CharField(max_length=180)
    content = models.TextField()

class Coupon(models.Model):
    DISCOUNT_TYPES = [("percent", "Percentage"), ("fixed", "Fixed amount")]
    code = models.CharField(max_length=40, unique=True)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_order = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    uses = models.PositiveIntegerField(default=0)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

class Order(models.Model):
    STATUS_CHOICES = [
        ("placed", "Order placed"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("out_for_delivery", "Out for delivery"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]
    PAYMENT_CHOICES = [("cod", "Cash on Delivery"), ("razorpay", "Razorpay")]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(max_length=22, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="orders", null=True, blank=True, on_delete=models.SET_NULL)
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=25)
    address = models.CharField(max_length=300)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=12)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    shipping_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    coupon_code = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="placed")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES)
    payment_status = models.CharField(max_length=20, default="pending")
    idempotency_key = models.UUIDField(unique=True, null=True, blank=True)
    razorpay_order_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def total_amount(self):
        return self.total

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"AN{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order #{self.id} - {self.user} - Rs.{self.total_amount}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name="order_items", on_delete=models.PROTECT)
    product_name = models.CharField(max_length=180)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

class CustomerAddress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="store_addresses", on_delete=models.CASCADE)
    label = models.CharField(max_length=40, default="Home")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=25)
    address = models.CharField(max_length=300)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=12)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]

class CartItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="store_cart_items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name="cart_items", on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="unique_user_cart_product"),
        ]

class WishlistItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="store_wishlist_items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name="wishlist_items", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="unique_user_wishlist_product"),
        ]

class ProductReview(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="store_product_reviews", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name="reviews", on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=120, blank=True)
    body = models.TextField(max_length=2000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="unique_user_product_review"),
            models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name="product_review_rating_1_to_5"),
        ]

class PaymentTransaction(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("created", "Pending"),
        ("paid", "Success"),
        ("failed", "Failed"),
        ("cancelled", "Cancelled"),
    ]
    order = models.ForeignKey(Order, related_name="payment_transactions", on_delete=models.CASCADE)
    razorpay_order_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    razorpay_payment_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True, default="")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="created")
    failure_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Payment"
        verbose_name_plural = "Payments"

    def __str__(self):
        return f"{self.razorpay_payment_id} - Rs.{self.amount} - {self.status}"

class ContactMessage(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
