from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import CartItem, Category, ContactMessage, Coupon, CustomerAddress, Order, OrderItem, Product, ProductReview, SitePage

User = get_user_model()

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description", "image", "position", "is_visible"]

class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    review_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()

    def get_review_count(self, obj):
        return len(obj.reviews.all())

    def get_average_rating(self, obj):
        ratings = [review.rating for review in obj.reviews.all()]
        return round(sum(ratings) / len(ratings), 2) if ratings else None

    class Meta:
        model = Product
        fields = ["id", "name", "slug", "category", "category_name", "category_slug", "description", "image", "price", "compare_at_price", "stock", "review_count", "average_rating", "is_visible", "is_featured", "is_bestseller", "is_new_arrival", "badge", "created_at"]

class CustomerAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress
        fields = ["id", "label", "full_name", "phone", "address", "city", "postal_code", "is_default"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        address = super().create(validated_data)
        if address.is_default:
            CustomerAddress.objects.filter(user=address.user).exclude(pk=address.pk).update(is_default=False)
        elif not CustomerAddress.objects.filter(user=address.user, is_default=True).exists():
            address.is_default = True
            address.save(update_fields=["is_default"])
        return address

    def update(self, instance, validated_data):
        address = super().update(instance, validated_data)
        if address.is_default:
            CustomerAddress.objects.filter(user=address.user).exclude(pk=address.pk).update(is_default=False)
        return address

class CartItemReadSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="product_id", read_only=True)
    name = serializers.CharField(source="product.name", read_only=True)
    slug = serializers.CharField(source="product.slug", read_only=True)
    category_name = serializers.CharField(source="product.category.name", read_only=True)
    category_slug = serializers.CharField(source="product.category.slug", read_only=True)
    image = serializers.URLField(source="product.image", read_only=True)
    price = serializers.DecimalField(source="product.price", max_digits=10, decimal_places=2, read_only=True)
    stock = serializers.IntegerField(source="product.stock", read_only=True)

    class Meta:
        model = CartItem
        fields = ["id", "name", "slug", "category_name", "category_slug", "image", "price", "stock", "quantity"]

class CartItemWriteSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(is_visible=True))
    quantity = serializers.IntegerField(min_value=1)

    def validate(self, attrs):
        if attrs["quantity"] > attrs["product"].stock:
            raise serializers.ValidationError({"quantity": f"Only {attrs['product'].stock} of this product are available."})
        return attrs

class ProductReviewSerializer(serializers.ModelSerializer):
    reviewer = serializers.SerializerMethodField()

    class Meta:
        model = ProductReview
        fields = ["id", "reviewer", "rating", "title", "body", "created_at"]
        read_only_fields = ["id", "reviewer", "created_at"]

    def get_reviewer(self, obj):
        return obj.user.first_name or "Verified customer"

class ProductReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductReview
        fields = ["rating", "title", "body"]

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value

class CustomerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["email", "first_name", "last_name"]

    def validate_email(self, value):
        email = value.strip().lower()
        existing = User.objects.filter(email__iexact=email)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def update(self, instance, validated_data):
        email = validated_data.get("email", instance.email)
        instance.username = email
        return super().update(instance, validated_data)

class SitePageSerializer(serializers.ModelSerializer):
    class Meta:
        model = SitePage
        fields = ["slug", "title", "content"]

class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = ["id", "code", "discount_type", "discount_value", "minimum_order", "usage_limit", "uses", "starts_at", "ends_at", "is_active"]
        read_only_fields = ["uses"]
    def validate_code(self, value):
        code = value.strip().upper()
        existing = Coupon.objects.filter(code__iexact=code)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("A coupon with this code already exists.")
        return code
    def validate_discount_value(self, value):
        if value <= 0:
            raise serializers.ValidationError("Discount value must be greater than zero.")
        discount_type = self.initial_data.get("discount_type", getattr(self.instance, "discount_type", None))
        if discount_type == "percent" and value > 100:
            raise serializers.ValidationError("Percentage discounts cannot exceed 100.")
        return value
    def validate(self, attrs):
        starts_at = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends_at = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if starts_at and ends_at and ends_at <= starts_at:
            raise serializers.ValidationError({"ends_at": "End time must be after the start time."})
        if attrs.get("minimum_order", 0) < 0:
            raise serializers.ValidationError({"minimum_order": "Minimum order cannot be negative."})
        return attrs

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    class Meta:
        model = User
        fields = ["id", "email", "password", "first_name"]
    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            is_active=False,
        )
        return user

class OrderItemReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["product_name", "quantity", "unit_price"]

class OrderLineInputSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(is_visible=True))
    quantity = serializers.IntegerField(min_value=1)

class OrderCreateSerializer(serializers.Serializer):
    idempotency_key = serializers.UUIDField()
    items = OrderLineInputSerializer(many=True, allow_empty=False)
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=25)
    address = serializers.CharField(max_length=300)
    city = serializers.CharField(max_length=100)
    postal_code = serializers.CharField(max_length=12)
    payment_method = serializers.ChoiceField(choices=["cod", "razorpay"])
    coupon_code = serializers.CharField(max_length=40, required=False, allow_blank=True)

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemReadSerializer(many=True, read_only=True)
    customer_email = serializers.EmailField(source="email", read_only=True)
    class Meta:
        model = Order
        fields = ["id", "order_number", "full_name", "email", "customer_email", "phone", "address", "city", "postal_code", "subtotal", "shipping_fee", "total", "discount_amount", "coupon_code", "status", "payment_method", "payment_status", "created_at", "items"]
        read_only_fields = ["id", "order_number", "full_name", "email", "phone", "address", "city", "postal_code", "subtotal", "shipping_fee", "total", "discount_amount", "coupon_code", "payment_method", "payment_status", "created_at", "items"]

class OrderTrackingSerializer(serializers.ModelSerializer):
    items = OrderItemReadSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["order_number", "status", "payment_status", "created_at", "subtotal", "shipping_fee", "total", "items"]

class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "message"]
