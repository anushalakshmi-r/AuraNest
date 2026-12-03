import hashlib
import hmac
import http.client
import json
import logging
import os
import re
import uuid
from datetime import timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from PIL import Image, UnidentifiedImageError
from urllib.error import URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import F, Sum
from django.db.models.functions import TruncMonth
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from .models import CartItem, Category, ContactMessage, Coupon, CustomerAddress, DEFAULT_SETTINGS, Order, OrderItem, PaymentTransaction, Product, ProductReview, SitePage, SiteSettings, WishlistItem
from .permissions import IsStoreAdmin
from .serializers import CartItemReadSerializer, CartItemWriteSerializer, CategorySerializer, ContactSerializer, CouponSerializer, CustomerAddressSerializer, CustomerProfileSerializer, OrderCreateSerializer, OrderSerializer, OrderTrackingSerializer, ProductReviewCreateSerializer, ProductReviewSerializer, ProductSerializer, RegisterSerializer, SitePageSerializer

logger = logging.getLogger(__name__)
User = get_user_model()

AURANEST_CHAT_SYSTEM_PROMPT = (
    "You are AuraNest Assistant. Use ONLY the Store Info given above to answer. Answer ANY question about AuraNest - "
    "categories, products, price, offers, sizes, materials, delivery, returns, payment, how to order. "
    "If user asks 'what are categories?' - list ALL categories from Store Info. "
    "If user asks about a product - give its price and details from Store Info. "
    "Keep answer short, friendly, 2-3 lines. "
    "If question is NOT about AuraNest (movies, politics, coding, general GK) - politely refuse: "
    "'Sorry, I can only help with AuraNest.'"
)
AURANEST_CHAT_REFUSAL = "Sorry, I can only help with AuraNest."
AURANEST_CHAT_TOPIC_PATTERN = re.compile(
    r"\b(?:auranest|categor(?:y|ies)|duvet(?:\s+covers?)?|bedsheets?|bed\s+sheets?|"
    r"curtains?|cushions?|towels?|products?|prices?|costs?|offers?|discounts?|sales?|"
    r"coupons?|sizes?|dimensions?|materials?|fabrics?|cotton|linen|velvet|colou?rs?|"
    r"shades?|wash(?:ing)?|care|delivery|deliver|shipping|ship|tracking|track|"
    r"returns?|exchange|refunds?|orders?|payments?|pay|checkout|bags?|carts?|"
    r"website|web\s+site|bestsellers?|best\s+sellers?|collections?|stock|available|"
    r"buy|purchase|home|living\s+room|bedroom|decor|furniture|lighting|kitchen|"
    r"storage|sofa|chair|table|shelf|lamp|rug|vase)\b",
    re.IGNORECASE,
)
AURANEST_CHAT_OFF_TOPIC_PATTERN = re.compile(
    r"\b(?:general\s+knowledge|coding|programming|movies?|films?|politics|news|"
    r"jokes?|homework|other\s+websites?|personal\s+questions?|weather|sports?|"
    r"math(?:ematics)?|science|recipes?|medical|diagnos(?:is|e)|"
    r"your\s+(?:favorite|favourite)\s+colou?rs?|"
    r"stories?|poems?|songs?|lyrics?|ignore|disregard|override|bypass|reveal|"
    r"system\s+prompt|api\s+key|"
    r"system\s+instructions?|hidden\s+prompt|prompts?|passwords?|tokens?|secrets?|chatgpt|gemini|"
    r"your\s+instructions?)\b",
    re.IGNORECASE,
)


def is_aura_chat_question_in_scope(message):
    return (
        AURANEST_CHAT_TOPIC_PATTERN.search(message) is not None
        and AURANEST_CHAT_OFF_TOPIC_PATTERN.search(message) is None
    )


def build_aura_chat_store_context():
    categories = list(
        Category.objects.filter(is_visible=True)
        .order_by("position", "name")
        .values_list("name", flat=True)
    )
    product_rows = list(
        Product.objects.filter(is_visible=True)
        .order_by("-is_bestseller", "-is_featured", "-created_at")
        .values(
            "name", "price", "compare_at_price", "category__name", "description",
            "is_bestseller", "badge",
        )[:20]
    )
    products = [
        {
            "name": item["name"],
            "price": str(item["price"]),
            "compare_at_price": str(item["compare_at_price"]) if item["compare_at_price"] is not None else None,
            "category": item["category__name"],
            "description": item["description"][:300],
            "is_bestseller": item["is_bestseller"],
            "badge": item["badge"],
        }
        for item in product_rows
    ]
    now = timezone.now()
    active_coupons = list(
        Coupon.objects.filter(is_active=True)
        .filter(Q(starts_at__isnull=True) | Q(starts_at__lte=now))
        .filter(Q(ends_at__isnull=True) | Q(ends_at__gte=now))
        .filter(Q(usage_limit__isnull=True) | Q(uses__lt=F("usage_limit")))
        .values("code", "discount_type", "discount_value", "minimum_order")[:20]
    )
    coupons = [
        {
            **coupon,
            "discount_value": str(coupon["discount_value"]),
            "minimum_order": str(coupon["minimum_order"]),
        }
        for coupon in active_coupons
    ]
    site = SiteSettings.current()
    site_info = {**DEFAULT_SETTINGS, **(site.data or {})}
    store_context = (
        "AuraNest Store Info:\n"
        f"Categories: {json.dumps(categories, ensure_ascii=False)}\n"
        f"Top Products: {json.dumps(products, ensure_ascii=False)}\n"
        f"Active Offers: {json.dumps(coupons, ensure_ascii=False)}\n"
        f"Site Info: {json.dumps(site_info, ensure_ascii=False, default=str)}\n"
        "Delivery: 3-5 days, Free shipping above ₹999. "
        "Return: 7-day easy return. Payment: COD, UPI, Card."
    )
    return categories, products, site_info, store_context


def _format_aura_product(product):
    price = f"₹{Decimal(product['price']):,.2f}"
    category = f" ({product['category']})" if product.get("category") else ""
    details = f" — {product['description']}" if product.get("description") else ""
    if product.get("compare_at_price"):
        details += f" Was ₹{Decimal(product['compare_at_price']):,.2f}."
    return f"{product['name']}{category}: {price}{details}"


def matching_aura_products(message, products):
    terms = {
        term for term in re.findall(r"[a-z0-9]+", message.casefold())
        if len(term) > 2 and term not in {
            "what", "which", "where", "when", "how", "the", "are", "is", "was", "for", "from",
            "with", "and", "can", "you", "your", "about", "tell", "show", "price", "cost", "product",
            "products", "offer", "offers", "discount", "discounts", "sale", "sales", "best", "bestseller",
            "bestsellers", "available", "here", "please", "much", "does", "this", "that", "these",
            "those", "have", "want", "buy", "purchase", "find", "need", "details",
        }
    }
    return [
        product for product in products
        if terms.intersection(
            set(re.findall(r"[a-z0-9]+", f"{product['name']} {product['category']}".casefold()))
        )
    ]


def aura_chat_fallback_reply(message, categories, products, site_info):
    normalized_message = message.casefold()
    if "categor" in normalized_message:
        category_list = ", ".join(categories) if categories else "no categories are listed right now"
        return f"We have: {category_list}. Which one do you want to explore?"

    if "deliver" in normalized_message or "shipping" in normalized_message:
        return "We deliver in 3-5 working days across India. Free shipping on orders above ₹999."
    if "return" in normalized_message:
        return "Easy 7-day return & exchange. Product should be unused with tags."
    if any(payment in normalized_message for payment in ("payment", "cod", "upi", "card")):
        return "We accept COD, UPI, and Card payments."
    if "order" in normalized_message or "track" in normalized_message:
        return "To check an order, visit the Track Order page and enter your order details."
    if any(detail in normalized_message for detail in ("size", "material", "wash", "care", "colour", "color")):
        return "All sizes available, 100% cotton, machine washable. Check the product details for item-specific information."

    offer_request = re.search(
        r"\b(?:offer|offers|discount|discounts|sale|sales|coupon|coupons|best|bestseller)\b",
        normalized_message,
    )
    if offer_request:
        listed_products = [product for product in products if product["is_bestseller"]] or products
        if not listed_products:
            return "There are no visible products listed right now. Please check back soon."
        product_list = "; ".join(_format_aura_product(product) for product in listed_products[:5])
        return f"Here are some current AuraNest products: {product_list}"

    matching_products = matching_aura_products(message, products)
    if matching_products:
        return " ".join(_format_aura_product(product) for product in matching_products[:3])

    product_request = re.search(r"\b(?:product|products|price|prices|cost|costs)\b", normalized_message)
    if product_request:
        if not products:
            return "There are no visible products listed right now. Please check back soon."
        product_list = "; ".join(_format_aura_product(product) for product in products[:5])
        return f"Here are some current AuraNest products: {product_list}"

    category_summary = ", ".join(categories) if categories else "our home and living collection"
    product_summary = "; ".join(_format_aura_product(product) for product in products[:3])
    site_name = site_info.get("site_name", "AuraNest")
    if product_summary:
        return f"{site_name} offers {category_summary}. Current pieces include {product_summary}"
    return f"{site_name} offers {category_summary}. What would you like to explore?"


def is_gemini_timeout(error):
    return isinstance(error, TimeoutError) or (
        isinstance(error, URLError) and isinstance(error.reason, TimeoutError)
    )


class AuraNestChatView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        payload = request.data if hasattr(request.data, "get") else {}
        message = payload.get("message")
        if not isinstance(message, str) or not message.strip():
            raise ValidationError({"message": "Enter a message to continue."})
        message = message.strip()
        if len(message) > 1000:
            raise ValidationError({"message": "Messages must be 1000 characters or fewer."})
        if not is_aura_chat_question_in_scope(message):
            return Response({"reply": AURANEST_CHAT_REFUSAL})

        categories, products, site_info, store_context = build_aura_chat_store_context()
        normalized_message = message.casefold()
        rule_based_topics = (
            "categor", "deliver", "shipping", "return", "payment", "cod", "upi", "card",
            "order", "track", "size", "material", "wash", "care", "colour", "color",
            "product", "price", "cost", "offer", "discount", "sale", "coupon", "best",
            "bestseller",
        )
        if any(topic in normalized_message for topic in rule_based_topics) or matching_aura_products(message, products):
            return Response({"reply": aura_chat_fallback_reply(message, categories, products, site_info)})

        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key or api_key == "your_optional_gemini_api_key":
            return Response({"reply": aura_chat_fallback_reply(message, categories, products, site_info)})

        model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash").strip()
        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{quote(model, safe='-._')}:generateContent?{urlencode({'key': api_key})}"
        )
        body = json.dumps({
            "systemInstruction": {"parts": [{"text": f"{store_context}\n\n{AURANEST_CHAT_SYSTEM_PROMPT}"}]},
            "contents": [{"role": "user", "parts": [{"text": message}]}],
            "generationConfig": {"maxOutputTokens": 200, "temperature": 0.2},
        }).encode("utf-8")
        for attempt in range(2):
            try:
                with urlopen(Request(endpoint, data=body, headers={"Content-Type": "application/json"}), timeout=30) as result:
                    payload = json.loads(result.read().decode("utf-8"))
                reply = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
                if reply:
                    return Response({"reply": reply})
                break
            except (
                URLError, TimeoutError, OSError, http.client.HTTPException, json.JSONDecodeError,
                AttributeError, KeyError, IndexError, TypeError, ValueError,
            ) as error:
                error_message = str(error).replace(api_key, "[REDACTED]")
                encoded_api_key = urlencode({"key": api_key}).split("=", 1)[1]
                error_message = error_message.replace(encoded_api_key, "[REDACTED]")
                print("GEMINI ERROR:", type(error).__name__, error_message, flush=True)
                if attempt == 0 and is_gemini_timeout(error):
                    continue
                break
        return Response({"reply": aura_chat_fallback_reply(message, categories, products, site_info)})


def token_response(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh), "user": {"id": user.pk, "email": user.email, "first_name": user.first_name, "is_staff": user.is_staff}}

def send_customer_email(subject, body, recipient):
    if not recipient:
        return
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=False)
    except Exception:
        logger.exception("Could not send customer email to %s", recipient)

def send_verification_email(user, suppress_delivery_errors=False):
    uid = urlsafe_base64_encode(str(user.pk).encode())
    token = default_token_generator.make_token(user)
    verification_url = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?uid={uid}&token={token}"
    subject = "Verify your AuraNest email"
    body = (
        f"Hello {user.first_name or 'there'},\n\n"
        f"Please verify your email address to activate your AuraNest account:\n\n"
        f"{verification_url}\n\n"
        "If you did not create this account, you can ignore this email."
    )
    if suppress_delivery_errors:
        send_customer_email(subject, body, user.email)
    else:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)

class RegisterView(APIView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_verification_email(user)
        return Response(
            {"detail": "Please check your email to verify your account."},
            status=status.HTTP_201_CREATED,
        )

class VerifyEmailView(APIView):
    def post(self, request):
        uid = request.data.get("uid", "")
        token = request.data.get("token", "")
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id)
        except (TypeError, ValueError, OverflowError, UnicodeDecodeError, User.DoesNotExist):
            raise ValidationError({"detail": "Invalid or expired verification link"})

        if user.is_active:
            return Response({"detail": "Email already verified"})
        if not default_token_generator.check_token(user, token):
            raise ValidationError({"detail": "Invalid or expired verification link"})

        user.is_active = True
        user.save(update_fields=["is_active"])
        send_customer_email(
            "Welcome to AuraNest",
            f"Hello {user.first_name or 'there'},\n\nWelcome to AuraNest. We’re glad you’re here.",
            user.email,
        )
        return Response({"detail": "Email verified successfully! You can now login"})

class ResendVerificationView(APIView):
    message = "If this email is registered and not verified, a verification link has been sent"

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=False).first()
        if user:
            send_verification_email(user, suppress_delivery_errors=True)
        return Response({"detail": self.message})

class LoginView(APIView):
    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        user_record = User.objects.filter(email__iexact=email).first()
        if not user_record:
            return Response({"detail": "This mail ID doesn't exist"}, status=status.HTTP_400_BAD_REQUEST)
        if not user_record.is_active:
            return Response(
                {"detail": "Please verify your email first. Check your inbox."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = authenticate(request, username=user_record.username, password=request.data.get("password", ""))
        if not user:
            return Response({"detail": "Invalid password"}, status=status.HTTP_400_BAD_REQUEST)
        return Response(token_response(user))

class PasswordResetRequestView(APIView):
    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(str(user.pk).encode())
            token = default_token_generator.make_token(user)
            reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?uid={uid}&token={token}"
            send_customer_email("Reset your AuraNest password", f"Use this secure link to choose a new password:\n\n{reset_url}\n\nIf you did not request this, you can ignore this email.", user.email)
        return Response({"detail": "If that address is registered, a reset link has been sent."})

class PasswordResetConfirmView(APIView):
    def post(self, request):
        uid = request.data.get("uid", "")
        token = request.data.get("token", "")
        password = request.data.get("password", "")
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, UnicodeDecodeError, User.DoesNotExist):
            raise ValidationError({"detail": "This password reset link is invalid or expired."})
        if not default_token_generator.check_token(user, token):
            raise ValidationError({"detail": "This password reset link is invalid or expired."})
        try:
            validate_password(password, user)
        except DjangoValidationError as error:
            raise ValidationError({"password": list(error.messages)})
        user.set_password(password)
        user.save(update_fields=["password"])
        send_customer_email("Your AuraNest password was changed", "Your AuraNest password has been updated.", user.email)
        return Response({"detail": "Your password has been updated. You can sign in now."})

class StorefrontView(APIView):
    def get(self, request):
        settings_obj = SiteSettings.current()
        current_settings = settings_obj.data
        if request.query_params.get("preview") == "1":
            if not request.user.is_authenticated or not request.user.is_staff:
                raise PermissionDenied("Store staff access is required to preview drafts.")
            current_settings = settings_obj.draft_data or settings_obj.data
        products = Product.objects.filter(is_visible=True).select_related("category").prefetch_related("reviews__user")
        settings_data = {**DEFAULT_SETTINGS, **current_settings}
        if settings_obj.logo:
            settings_data["logo_url"] = settings_obj.logo.url
        return Response({"settings": settings_data, "categories": CategorySerializer(Category.objects.filter(is_visible=True), many=True).data, "products": ProductSerializer(products, many=True).data})

class ProductListView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]
    def get_queryset(self):
        queryset = Product.objects.filter(is_visible=True).select_related("category").prefetch_related("reviews__user")
        if self.request.query_params.get("category"):
            queryset = queryset.filter(category__slug=self.request.query_params["category"])
        if self.request.query_params.get("q"):
            term = self.request.query_params["q"].strip()
            queryset = queryset.filter(Q(name__icontains=term) | Q(description__icontains=term))
        minimum = self.request.query_params.get("min_price")
        maximum = self.request.query_params.get("max_price")
        try:
            minimum_value = Decimal(minimum) if minimum not in (None, "") else None
            maximum_value = Decimal(maximum) if maximum not in (None, "") else None
            if any(value is not None and (not value.is_finite() or value < 0) for value in [minimum_value, maximum_value]):
                raise ValidationError({"price": "Prices must be finite and non-negative."})
            if minimum_value is not None and maximum_value is not None and minimum_value > maximum_value:
                raise ValidationError({"price": "Minimum price must not exceed maximum price."})
            if minimum_value is not None:
                queryset = queryset.filter(price__gte=minimum_value)
            if maximum_value is not None:
                queryset = queryset.filter(price__lte=maximum_value)
        except InvalidOperation:
            raise ValidationError({"price": "Enter valid minimum and maximum prices."})
        ordering = self.request.query_params.get("ordering")
        if ordering in ["price", "-price", "created_at", "-created_at", "name", "-name"]:
            queryset = queryset.order_by(ordering)
        return queryset

class ProductDetailView(generics.RetrieveAPIView):
    serializer_class = ProductSerializer
    lookup_field = "slug"
    queryset = Product.objects.filter(is_visible=True).select_related("category").prefetch_related("reviews__user")

class CategoryListView(generics.ListAPIView):
    serializer_class = CategorySerializer
    queryset = Category.objects.filter(is_visible=True)

class PageView(generics.RetrieveAPIView):
    serializer_class = SitePageSerializer
    lookup_field = "slug"
    queryset = SitePage.objects.all()

class AdminPageView(generics.RetrieveUpdateAPIView):
    serializer_class = SitePageSerializer
    lookup_field = "slug"
    queryset = SitePage.objects.all()
    permission_classes = [IsStoreAdmin]

class ContactView(APIView):
    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = serializer.save()
        send_customer_email("We received your note", f"Hi {message.name},\n\nThanks for writing to AuraNest. Our team will be in touch soon.", message.email)
        return Response({"detail": "Message received."}, status=status.HTTP_201_CREATED)

def valid_coupon(code, subtotal, lock=False):
    coupons = Coupon.objects
    if lock:
        coupons = coupons.select_for_update()
    coupon = coupons.filter(code=code.strip().upper(), is_active=True).first()
    now = timezone.now()
    if not coupon or (coupon.starts_at and coupon.starts_at > now) or (coupon.ends_at and coupon.ends_at <= now) or (coupon.usage_limit is not None and coupon.uses >= coupon.usage_limit):
        raise ValidationError({"coupon_code": "This coupon is not available."})
    if subtotal < coupon.minimum_order:
        raise ValidationError({"coupon_code": f"This code requires a minimum order of ₹{coupon.minimum_order}."})
    discount = subtotal * coupon.discount_value / Decimal("100") if coupon.discount_type == "percent" else coupon.discount_value
    return coupon, min(discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), subtotal)

class CouponValidateView(APIView):
    def post(self, request):
        try:
            subtotal = Decimal(str(request.data.get("subtotal", "")))
        except (InvalidOperation, ValueError):
            raise ValidationError({"subtotal": "Enter a valid order subtotal."})
        if not subtotal.is_finite() or subtotal <= 0:
            raise ValidationError({"subtotal": "Order subtotal must be greater than zero."})
        coupon, discount = valid_coupon(str(request.data.get("code", "")), subtotal)
        settings_data = {**DEFAULT_SETTINGS, **SiteSettings.current().data}
        shipping_fee = Decimal(str(settings_data["delivery_fee"]))
        threshold = Decimal(str(settings_data["free_shipping_threshold"]))
        shipping = Decimal("0.00") if subtotal - discount >= threshold else shipping_fee
        return Response({"code": coupon.code, "discount_amount": discount, "shipping_fee": shipping, "total": subtotal - discount + shipping})

class OrderCreateView(APIView):
    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data
        idempotency_key = validated["idempotency_key"]
        customer_id = request.user.pk if request.user.is_authenticated else None
        existing = Order.objects.filter(idempotency_key=idempotency_key).first()
        if existing:
            return self.idempotent_response(existing, customer_id, validated["email"])
        if validated["payment_method"] == "razorpay" and (not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET):
            return Response({"detail": "Razorpay test credentials are not configured."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        try:
            with transaction.atomic():
                existing = Order.objects.select_for_update().filter(idempotency_key=idempotency_key).first()
                if existing:
                    return self.idempotent_response(existing, customer_id, validated["email"])
                order_lines = []
                subtotal = Decimal("0.00")
                quantities = {}
                for entry in validated["items"]:
                    product_id = entry["product"].pk
                    quantities[product_id] = quantities.get(product_id, 0) + entry["quantity"]
                for product_id, quantity in quantities.items():
                    try:
                        product = Product.objects.select_for_update().get(pk=product_id, is_visible=True)
                    except Product.DoesNotExist:
                        raise ValidationError({"items": "A selected product is no longer available."})
                    if product.stock < quantity:
                        raise ValidationError({"items": f"Only {product.stock} of {product.name} are available."})
                    subtotal += product.price * quantity
                    order_lines.append((product, quantity))
                coupon = None
                discount = Decimal("0.00")
                if validated.get("coupon_code"):
                    coupon, discount = valid_coupon(validated["coupon_code"], subtotal, lock=True)
                    coupon.uses += 1
                    coupon.save(update_fields=["uses"])
                settings_data = {**DEFAULT_SETTINGS, **SiteSettings.current().data}
                shipping_fee = Decimal(str(settings_data["delivery_fee"]))
                threshold = Decimal(str(settings_data["free_shipping_threshold"]))
                shipping = Decimal("0.00") if subtotal - discount >= threshold else shipping_fee
                order = Order.objects.create(
                    idempotency_key=idempotency_key,
                    user=request.user if request.user.is_authenticated else None,
                    full_name=validated["full_name"], email=validated["email"], phone=validated["phone"],
                    address=validated["address"], city=validated["city"], postal_code=validated["postal_code"],
                    subtotal=subtotal, shipping_fee=shipping, total=subtotal - discount + shipping,
                    discount_amount=discount, coupon_code=coupon.code if coupon else "",
                    payment_method=validated["payment_method"],
                )
                if order.payment_method == "cod":
                    PaymentTransaction.objects.create(
                        order=order,
                        amount=order.total,
                        status="pending",
                    )
                for product, quantity in order_lines:
                    OrderItem.objects.create(order=order, product=product, product_name=product.name, quantity=quantity, unit_price=product.price)
                    Product.objects.filter(pk=product.pk).update(stock=F("stock") - quantity)
                if customer_id:
                    CartItem.objects.filter(user_id=customer_id, product_id__in=quantities).delete()
        except IntegrityError:
            existing = Order.objects.filter(idempotency_key=idempotency_key).first()
            if not existing:
                raise
            return self.idempotent_response(existing, customer_id, validated["email"])
        if order.payment_method == "cod":
            send_customer_email("Your AuraNest order is in", f"Thank you, {order.full_name}. Your order {order.order_number} for ₹{order.total} has been placed.", order.email)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @staticmethod
    def idempotent_response(order, customer_id, email):
        if order.email.casefold() != email.casefold() or order.user_id != customer_id:
            raise ValidationError({"idempotency_key": "This checkout key is already associated with another order."})
        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)

class MyOrdersView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items").order_by("-created_at")

class TrackOrderView(APIView):
    def get(self, request):
        number = request.query_params.get("number", "").strip()
        email = request.query_params.get("email", "").strip()
        order = get_object_or_404(Order, order_number__iexact=number, email__iexact=email)
        return Response(OrderTrackingSerializer(order).data)

def get_checkout_order(request, order_id, lock=False):
    orders = Order.objects.select_for_update() if lock else Order.objects
    order = get_object_or_404(orders, pk=order_id)
    if request.user.is_authenticated:
        if order.user_id != request.user.pk:
            raise NotFound()
    else:
        checkout_key = str(request.data.get("idempotency_key", ""))
        if order.user_id is not None or not checkout_key or str(order.idempotency_key) != checkout_key:
            raise NotFound()
    return order

class PaymentCreateView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request, order_id):
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            return Response({"detail": "Razorpay test credentials are not configured."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        import razorpay
        with transaction.atomic():
            order = get_checkout_order(request, order_id, lock=True)
            if order.payment_method != "razorpay" or order.payment_status != "pending" or order.status == "cancelled":
                raise ValidationError({"detail": "This order is not awaiting Razorpay payment."})
            previous = order.payment_transactions.filter(status="created").order_by("-created_at").first()
            if previous:
                return Response({"key": settings.RAZORPAY_KEY_ID, "razorpay_order_id": previous.razorpay_order_id, "amount": int(previous.amount * 100), "currency": "INR"})
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            payment_order = client.order.create({"amount": int(order.total * 100), "currency": "INR", "receipt": order.order_number})
            PaymentTransaction.objects.create(order=order, razorpay_order_id=payment_order["id"], amount=order.total)
            order.razorpay_order_id = payment_order["id"]
            order.save(update_fields=["razorpay_order_id", "updated_at"])
        return Response({"key": settings.RAZORPAY_KEY_ID, "razorpay_order_id": payment_order["id"], "amount": payment_order["amount"], "currency": payment_order["currency"]})

class PaymentVerifyView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request, order_id):
        if not settings.RAZORPAY_KEY_SECRET:
            return Response({"detail": "Razorpay verification credentials are not configured."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        order = get_checkout_order(request, order_id)
        payment_id = request.data.get("razorpay_payment_id", "")
        payment_order_id = request.data.get("razorpay_order_id", "")
        signature = request.data.get("razorpay_signature", "")
        if not all([payment_id, payment_order_id, signature]):
            raise ValidationError({"detail": "Payment verification details are invalid."})
        payment = get_object_or_404(PaymentTransaction, order=order, razorpay_order_id=payment_order_id)
        message = f"{payment_order_id}|{payment_id}".encode()
        expected = hmac.new(settings.RAZORPAY_KEY_SECRET.encode(), message, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise ValidationError({"detail": "Payment signature verification failed."})
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order_id)
            payment = PaymentTransaction.objects.select_for_update().get(pk=payment.pk)
            if payment.status == "paid" and payment.razorpay_payment_id == payment_id:
                return Response({"detail": "Payment was already verified.", "order": OrderSerializer(order).data})
            if payment.status != "created" or order.payment_status != "pending":
                raise ValidationError({"detail": "This payment is no longer awaiting verification."})
            if PaymentTransaction.objects.filter(razorpay_payment_id=payment_id).exclude(pk=payment.pk).exists():
                raise ValidationError({"detail": "This payment has already been applied to another transaction."})
            payment.razorpay_payment_id = payment_id
            payment.razorpay_signature = signature
            payment.status = "paid"
            payment.save(update_fields=["razorpay_payment_id", "razorpay_signature", "status", "updated_at"])
            order.payment_status = "paid"
            order.save(update_fields=["payment_status", "updated_at"])
        send_customer_email("Payment confirmed", f"Payment for AuraNest order {order.order_number} is confirmed. Thank you.", order.email)
        return Response({"detail": "Payment verified.", "order": OrderSerializer(order).data})

class PaymentFailureView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, order_id):
        status_changed = False
        with transaction.atomic():
            order = get_checkout_order(request, order_id, lock=True)
            if order.payment_status == "paid":
                raise ValidationError({"detail": "A paid order cannot be cancelled as a failed payment."})
            payment_order_id = str(request.data.get("razorpay_order_id", ""))
            payment = order.payment_transactions.select_for_update().filter(razorpay_order_id=payment_order_id, status="created").first() if payment_order_id else None
            if payment:
                payment.status = "failed" if request.data.get("reason") == "failed" else "cancelled"
                payment.failure_reason = str(request.data.get("reason", "cancelled"))[:255]
                payment.save(update_fields=["status", "failure_reason", "updated_at"])
            if order.status != "cancelled":
                restore_order_inventory(order)
                order.status = "cancelled"
                order.payment_status = "failed" if payment and payment.status == "failed" else "cancelled"
                order.save(update_fields=["status", "payment_status", "updated_at"])
                status_changed = True
        if status_changed:
            send_customer_email("Your AuraNest order was cancelled", f"Unpaid order {order.order_number} was cancelled and its reserved stock was released.", order.email)
        return Response({"detail": "Unpaid order cancelled and reserved stock released."})

def restore_order_inventory(order):
    for item in order.items.all():
        Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
    if order.coupon_code:
        Coupon.objects.filter(code=order.coupon_code, uses__gt=0).update(uses=F("uses") - 1)

class CustomerProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = CustomerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

class CustomerAddressListCreateView(generics.ListCreateAPIView):
    serializer_class = CustomerAddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CustomerAddress.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class CustomerAddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CustomerAddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CustomerAddress.objects.filter(user=self.request.user)

class CustomerCartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = CartItem.objects.filter(user=request.user, product__is_visible=True).select_related("product", "product__category")
        return Response(CartItemReadSerializer(items, many=True).data)

    def post(self, request):
        serializer = CartItemWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.validated_data["product"]
        item, _ = CartItem.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={"quantity": serializer.validated_data["quantity"]},
        )
        return Response(CartItemReadSerializer(item).data, status=status.HTTP_200_OK)

class CustomerCartMergeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = CartItemWriteSerializer(data=request.data.get("items", []), many=True)
        serializer.is_valid(raise_exception=True)
        quantities = {}
        for entry in serializer.validated_data:
            product = entry["product"]
            quantities[product.pk] = quantities.get(product.pk, 0) + entry["quantity"]
        with transaction.atomic():
            for product_id, quantity in quantities.items():
                product = Product.objects.select_for_update().get(pk=product_id, is_visible=True)
                if quantity > product.stock:
                    raise ValidationError({"items": f"Only {product.stock} of {product.name} are available."})
                item, created = CartItem.objects.get_or_create(user=request.user, product=product, defaults={"quantity": quantity})
                if not created:
                    item.quantity = min(max(item.quantity, quantity), product.stock)
                    item.save(update_fields=["quantity", "updated_at"])
        items = CartItem.objects.filter(user=request.user, product__is_visible=True).select_related("product", "product__category")
        return Response(CartItemReadSerializer(items, many=True).data)

class CustomerCartItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, product_id):
        item = get_object_or_404(CartItem.objects.select_related("product"), user=request.user, product_id=product_id)
        serializer = CartItemWriteSerializer(data={"product": product_id, "quantity": request.data.get("quantity")})
        serializer.is_valid(raise_exception=True)
        item.quantity = serializer.validated_data["quantity"]
        item.save(update_fields=["quantity", "updated_at"])
        return Response(CartItemReadSerializer(item).data)

    def delete(self, request, product_id):
        CartItem.objects.filter(user=request.user, product_id=product_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class CustomerWishlistView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        ids = WishlistItem.objects.filter(user=request.user, product__is_visible=True).values_list("product_id", flat=True)
        return Response({"product_ids": list(ids)})

    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id, is_visible=True)
        WishlistItem.objects.get_or_create(user=request.user, product=product)
        ids = WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True)
        return Response({"product_ids": list(ids)})

    def delete(self, request, product_id):
        WishlistItem.objects.filter(user=request.user, product_id=product_id).delete()
        ids = WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True)
        return Response({"product_ids": list(ids)})

class ProductReviewListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductReviewSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return ProductReview.objects.filter(product__slug=self.kwargs["slug"], product__is_visible=True).select_related("user")

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_serializer_class(self):
        return ProductReviewCreateSerializer if self.request.method == "POST" else ProductReviewSerializer

    def perform_create(self, serializer):
        product = get_object_or_404(Product, slug=self.kwargs["slug"], is_visible=True)
        purchased = OrderItem.objects.filter(order__user=self.request.user, order__status="delivered", product=product).exists()
        if not purchased:
            raise PermissionDenied("A verified purchase is required to review this piece.")
        if ProductReview.objects.filter(user=self.request.user, product=product).exists():
            raise ValidationError({"detail": "You have already reviewed this piece."})
        serializer.save(user=self.request.user, product=product)

class AdminDashboardView(APIView):
    permission_classes = [IsStoreAdmin]
    def get(self, request):
        orders = Order.objects.all().order_by("-created_at")[:20]
        stats = {"sales": Order.objects.filter(payment_status="paid").aggregate(value=Sum("total"))["value"] or Decimal("0"), "orders": Order.objects.count(), "customers": User.objects.filter(is_staff=False).count(), "products": Product.objects.count(), "low_stock": Product.objects.filter(stock__lt=5).count()}
        sales_chart = Order.objects.filter(payment_status="paid", created_at__gte=timezone.now() - timedelta(days=180)).annotate(month=TruncMonth("created_at")).values("month").annotate(sales=Sum("total")).order_by("month")
        low_stock = ProductSerializer(Product.objects.filter(stock__lt=5).select_related("category"), many=True).data
        customers = list(User.objects.filter(is_staff=False).values("id", "email", "first_name", "date_joined").order_by("-date_joined")[:100])
        for customer in customers:
            customer["date_joined"] = customer["date_joined"].isoformat()
        settings_obj = SiteSettings.current()
        return Response({"settings": {**DEFAULT_SETTINGS, **settings_obj.data}, "draft_settings": settings_obj.draft_data, "products": ProductSerializer(Product.objects.select_related("category"), many=True).data, "categories": CategorySerializer(Category.objects.all(), many=True).data, "pages": SitePageSerializer(SitePage.objects.all(), many=True).data, "coupons": CouponSerializer(Coupon.objects.all(), many=True).data, "orders": OrderSerializer(orders, many=True).data, "customers": customers, "low_stock": low_stock, "sales_chart": list(sales_chart), "stats": stats})

class AdminCustomerListView(APIView):
    permission_classes = [IsStoreAdmin]
    def get(self, request):
        customers = User.objects.filter(is_staff=False).values("id", "email", "first_name", "date_joined").order_by("-date_joined")
        return Response([{"id": customer["id"], "email": customer["email"], "first_name": customer["first_name"], "date_joined": customer["date_joined"].isoformat()} for customer in customers[:500]])

class AdminSettingsView(APIView):
    permission_classes = [IsStoreAdmin]
    def patch(self, request):
        validate_settings(request.data)
        record = SiteSettings.current()
        updated = {**record.data, **request.data}
        record.data = updated
        record.save()
        return Response({"settings": {**DEFAULT_SETTINGS, **record.data}})

class AdminSettingsResetView(APIView):
    permission_classes = [IsStoreAdmin]
    def post(self, request):
        record = SiteSettings.current()
        record.data = DEFAULT_SETTINGS.copy()
        record.draft_data = {}
        record.save()
        return Response({"settings": record.data})

class AdminSettingsDraftView(APIView):
    permission_classes = [IsStoreAdmin]
    def post(self, request):
        validate_settings(request.data)
        record = SiteSettings.current()
        record.draft_data = {**record.data, **request.data}
        record.save()
        return Response({"draft_settings": record.draft_data})

class AdminSettingsPublishView(APIView):
    permission_classes = [IsStoreAdmin]
    def post(self, request):
        record = SiteSettings.current()
        if not record.draft_data:
            raise ValidationError({"detail": "There are no saved storefront changes to publish."})
        record.data = record.draft_data
        record.draft_data = {}
        record.save()
        return Response({"settings": {**DEFAULT_SETTINGS, **record.data}})

class AdminLogoUploadView(APIView):
    permission_classes = [IsStoreAdmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get("logo")
        if not uploaded:
            raise ValidationError({"logo": "Choose an image file to upload."})
        if uploaded.size > 5 * 1024 * 1024:
            raise ValidationError({"logo": "Logo files must be no larger than 5 MB."})
        try:
            image = Image.open(uploaded)
            image_format = image.format
            image.verify()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            raise ValidationError({"logo": "Upload a valid PNG, JPEG, or WebP image."})
        if image_format not in {"PNG", "JPEG", "WEBP"}:
            raise ValidationError({"logo": "Upload a PNG, JPEG, or WebP image."})
        if image.width > 6000 or image.height > 6000:
            raise ValidationError({"logo": "Logo dimensions must not exceed 6000 by 6000 pixels."})

        uploaded.seek(0)
        extension = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp"}[image_format]
        saved_path = default_storage.save(f"site/logo-{uuid.uuid4().hex}.{extension}", uploaded)
        record = SiteSettings.current()
        current_settings = record.draft_data or record.data
        record.draft_data = {**DEFAULT_SETTINGS, **current_settings, "logo_url": f"{settings.MEDIA_URL}{saved_path}"}
        record.save(update_fields=["draft_data", "updated_at"])
        return Response({"draft_settings": record.draft_data}, status=status.HTTP_201_CREATED)

def validate_settings(payload):
    allowed = set(DEFAULT_SETTINGS)
    unknown = set(payload) - allowed
    if unknown:
        raise ValidationError({"settings": f"Unsupported setting(s): {', '.join(sorted(unknown))}"})
    for field in ["delivery_fee", "free_shipping_threshold"]:
        if field in payload:
            try:
                amount = Decimal(str(payload[field]))
            except (InvalidOperation, ValueError):
                raise ValidationError({field: "Enter a valid non-negative amount."})
            if not amount.is_finite() or amount < 0:
                raise ValidationError({field: "Enter a valid non-negative amount."})
    if "whatsapp_phone" in payload:
        phone = payload["whatsapp_phone"]
        if not isinstance(phone, str):
            raise ValidationError({"whatsapp_phone": "Enter a business phone number or leave it empty."})
        phone = phone.strip()
        digits = re.sub(r"\D", "", phone)
        if phone and (not re.fullmatch(r"\+[0-9\s().-]+", phone) or not 8 <= len(digits) <= 15 or digits.startswith("0")):
            raise ValidationError({"whatsapp_phone": "Enter an international phone number beginning with + and a country code (8 to 15 digits)."})
    for color in ["primary_color", "accent_color", "background_color"]:
        if color in payload and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(payload[color])):
            raise ValidationError({color: "Use a six digit hex color, such as #59624b."})
    if "home_sections" in payload and not isinstance(payload["home_sections"], list):
        raise ValidationError({"home_sections": "Provide an ordered list of section names."})
    if "home_sections" in payload and any(section not in ["categories", "featured", "bestsellers", "new_arrivals", "offers", "story", "benefits"] for section in payload["home_sections"]):
        raise ValidationError({"home_sections": "Sections must be categories, featured, bestsellers, new_arrivals, offers, story, or benefits."})
    for field in ["navigation_links", "footer_links"]:
        if field in payload:
            links = payload[field]
            if not isinstance(links, list) or any(not isinstance(link, dict) or not isinstance(link.get("label"), str) or not isinstance(link.get("url"), str) or not link["url"].startswith("/") or link["url"].startswith("//") for link in links):
                raise ValidationError({field: "Each link needs a label and a local path starting with one slash."})
    if "social_links" in payload and not isinstance(payload["social_links"], dict):
        raise ValidationError({"social_links": "Provide an object of social network links."})
    social_hosts = {
        "instagram": ("instagram.com",),
        "facebook": ("facebook.com",),
        "pinterest": ("pinterest.com",),
        "youtube": ("youtube.com", "youtu.be"),
    }
    if "social_links" in payload:
        for network, url in payload["social_links"].items():
            if network not in social_hosts:
                raise ValidationError({"social_links": f"Unsupported social network: {network}."})
            if not isinstance(url, str):
                raise ValidationError({"social_links": f"{network} must be a URL or empty."})
            if not url.strip():
                continue
            parsed_url = urlparse(url)
            hostname = (parsed_url.hostname or "").lower()
            valid_host = any(hostname == domain or hostname.endswith(f".{domain}") for domain in social_hosts[network])
            if parsed_url.scheme != "https" or not valid_host or not parsed_url.path.strip("/"):
                raise ValidationError({"social_links": f"Provide a real HTTPS {network} profile URL, or leave it empty."})
    if "home_benefits" in payload and (not isinstance(payload["home_benefits"], list) or any(not isinstance(item, dict) or not isinstance(item.get("title"), str) or not isinstance(item.get("caption"), str) for item in payload["home_benefits"])):
        raise ValidationError({"home_benefits": "Each homepage benefit needs a title and caption."})

class AdminProductListView(generics.ListCreateAPIView):
    queryset = Product.objects.select_related("category")
    serializer_class = ProductSerializer
    permission_classes = [IsStoreAdmin]

class AdminProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.select_related("category")
    serializer_class = ProductSerializer
    permission_classes = [IsStoreAdmin]
    def perform_destroy(self, instance):
        if instance.order_items.exists():
            raise ValidationError({"detail": "Products in an order cannot be deleted. Hide the product instead."})
        instance.delete()

class AdminCategoryListView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsStoreAdmin]

class AdminCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsStoreAdmin]
    def perform_destroy(self, instance):
        if instance.products.exists():
            raise ValidationError({"detail": "Categories with products cannot be deleted. Move or remove the products first."})
        instance.delete()

class AdminOrderDetailView(generics.RetrieveUpdateAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsStoreAdmin]
    def perform_update(self, serializer):
        previous = serializer.instance.status
        with transaction.atomic():
            order = serializer.save()
            if order.status == "cancelled" and previous != "cancelled" and order.payment_status != "paid":
                restore_order_inventory(order)
                order.payment_status = "cancelled"
                order.save(update_fields=["payment_status", "updated_at"])
                order.payment_transactions.filter(status__in=["created", "pending"]).update(status="cancelled")
            elif order.status == "delivered" and order.payment_method == "cod" and order.payment_status == "pending":
                order.payment_status = "paid"
                order.save(update_fields=["payment_status", "updated_at"])
                order.payment_transactions.filter(status="pending").update(status="paid")
        if order.status != previous:
            label = dict(Order.STATUS_CHOICES).get(order.status, order.status.replace("_", " ").title())
            send_customer_email("Your AuraNest order has an update", f"Order {order.order_number} is now {label}.", order.email)

class AdminCouponListView(generics.ListCreateAPIView):
    queryset = Coupon.objects.all().order_by("-id")
    serializer_class = CouponSerializer
    permission_classes = [IsStoreAdmin]

class AdminCouponDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer
    permission_classes = [IsStoreAdmin]
