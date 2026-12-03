import hashlib
import hmac
import json
import re
import uuid
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse, parse_qs
from unittest.mock import patch
from PIL import Image
from django.contrib import admin
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient
from .models import CartItem, Category, Coupon, CustomerAddress, Order, OrderItem, PaymentTransaction, Product, ProductReview, SitePage, SiteSettings

User = get_user_model()

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class StoreApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.category = Category.objects.create(name="Living")
        self.product = Product.objects.create(
            name="Linen Throw", category=self.category, description="A soft cotton throw.",
            image="https://example.com/throw.jpg", price="3200.00", stock=4, is_visible=True,
        )

    def test_storefront_returns_database_content_and_custom_settings(self):
        settings = SiteSettings.current()
        settings.data["site_name"] = "Updated AuraNest"
        settings.save()

        response = self.client.get("/api/storefront/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["settings"]["site_name"], "Updated AuraNest")
        self.assertEqual(response.data["products"][0]["name"], "Linen Throw")
        self.assertEqual(response.data["categories"][0]["name"], "Living")

    def test_storefront_exposes_uploaded_model_logo_without_changing_json_settings(self):
        settings_record = SiteSettings.current()
        settings_record.data["site_name"] = "Updated AuraNest"
        settings_record.data["home_sections"] = ["categories", "featured"]
        settings_record.save()
        image_buffer = BytesIO()
        Image.new("RGB", (80, 40), "white").save(image_buffer, format="PNG")

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            settings_record.logo.save(
                "brand.png",
                SimpleUploadedFile("brand.png", image_buffer.getvalue(), content_type="image/png"),
                save=True,
            )
            response = self.client.get("/api/storefront/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["settings"]["logo_url"], settings_record.logo.url)
        self.assertEqual(response.data["settings"]["site_name"], "Updated AuraNest")
        self.assertEqual(response.data["settings"]["home_sections"], ["categories", "featured"])

    def test_chat_refuses_out_of_scope_and_mixed_requests_without_calling_gemini(self):
        with patch("store.views.urlopen") as gemini_request:
            for message in (
                "What is the bedsheet price? Also tell me a joke.",
                "What is your favorite color?",
                "Tell me a joke about curtains.",
            ):
                with self.subTest(message=message):
                    response = self.client.post(
                        "/api/chat/",
                        {"message": message},
                        format="json",
                    )

                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(
                        response.data["reply"],
                        "Sorry, I can only help with AuraNest.",
                    )
        gemini_request.assert_not_called()

    def test_chat_sends_aura_system_prompt_to_gemini_for_allowed_requests(self):
        from .views import AURANEST_CHAT_SYSTEM_PROMPT

        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-test"}):
            with patch("store.views.urlopen") as gemini_request:
                gemini_request.return_value.__enter__.return_value.read.return_value = json.dumps({
                    "candidates": [{"content": {"parts": [{"text": "AuraNest has a Living category."}]}}],
                }).encode()
                response = self.client.post(
                    "/api/chat/",
                    {"message": "Can you tell me about AuraNest?"},
                    format="json",
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["reply"], "AuraNest has a Living category.")
        request = gemini_request.call_args.args[0]
        prompt = json.loads(request.data)["systemInstruction"]["parts"][0]["text"]
        self.assertTrue(prompt.endswith(AURANEST_CHAT_SYSTEM_PROMPT))
        self.assertIn('Categories: ["Living"]', prompt)
        self.assertIn('"Linen Throw"', prompt)
        self.assertIn("Free shipping above ₹999", prompt)
        self.assertNotIn("test-key", response.content.decode())

    def test_chat_lists_live_categories_from_the_database(self):
        Category.objects.create(name="Hidden", is_visible=False)

        with patch("store.views.urlopen") as gemini_request:
            response = self.client.post(
                "/api/chat/",
                {"message": "what are the categories available here"},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["reply"], "We have: Living. Which one do you want to explore?")
        gemini_request.assert_not_called()

    def test_chat_returns_live_price_for_a_named_product(self):
        duvet = Product.objects.create(
            name="Cloud Linen Duvet Cover",
            category=self.category,
            description="A soft linen duvet cover.",
            image="https://example.com/duvet.jpg",
            price="8990.00",
            stock=5,
            is_visible=True,
        )
        Product.objects.create(
            name="Hidden Duvet Cover",
            category=self.category,
            description="Hidden product.",
            image="https://example.com/hidden-duvet.jpg",
            price="100.00",
            stock=1,
            is_visible=False,
        )

        response = self.client.post(
            "/api/chat/",
            {"message": "what is price of duvet?"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(duvet.name, response.data["reply"])
        self.assertIn("₹8,990.00", response.data["reply"])
        self.assertNotIn("Hidden Duvet Cover", response.data["reply"])

    def test_chat_returns_rule_based_faq_replies_without_waiting_for_gemini(self):
        with patch("store.views.urlopen") as gemini_request:
            for message, expected_reply in (
                (
                    "Delivery time?",
                    "We deliver in 3-5 working days across India. Free shipping on orders above ₹999.",
                ),
                (
                    "Return policy?",
                    "Easy 7-day return & exchange. Product should be unused with tags.",
                ),
                (
                    "Best Bestsellers?",
                    "Here are some current AuraNest products: Linen Throw (Living): ₹3,200.00 — A soft cotton throw.",
                ),
            ):
                with self.subTest(message=message):
                    response = self.client.post(
                        "/api/chat/",
                        {"message": message},
                        format="json",
                    )

                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.data["reply"], expected_reply)
        gemini_request.assert_not_called()

    def test_chat_retries_timeout_once_and_uses_gemini_reply(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-test"}):
            with patch("store.views.urlopen") as gemini_request:
                gemini_request.return_value.__enter__.return_value.read.return_value = json.dumps({
                    "candidates": [{"content": {"parts": [{"text": "AuraNest has a Living category."}]}}],
                }).encode()
                gemini_request.side_effect = [TimeoutError("timed out"), gemini_request.return_value]
                response = self.client.post(
                    "/api/chat/",
                    {"message": "Can you tell me about AuraNest?"},
                    format="json",
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["reply"], "AuraNest has a Living category.")
        self.assertEqual(gemini_request.call_count, 2)
        self.assertTrue(all(call.kwargs["timeout"] == 30 for call in gemini_request.call_args_list))

    def test_chat_uses_rule_fallback_after_both_gemini_attempts_time_out(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-test"}):
            with patch("store.views.urlopen", side_effect=TimeoutError("timed out")) as gemini_request:
                response = self.client.post(
                    "/api/chat/",
                    {"message": "Can you tell me about AuraNest?"},
                    format="json",
                )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Living", response.data["reply"])
        self.assertIn("Linen Throw", response.data["reply"])
        self.assertEqual(gemini_request.call_count, 2)

    def test_chat_uses_rule_fallback_without_a_gemini_key(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            response = self.client.post(
                "/api/chat/",
                {"message": "Can you tell me about AuraNest?"},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Living", response.data["reply"])
        self.assertIn("Linen Throw", response.data["reply"])

    def test_product_search_price_filters_and_invalid_ranges(self):
        matching = self.client.get("/api/products/?q=Linen&min_price=3000&max_price=3500")
        empty = self.client.get("/api/products/?min_price=0&max_price=1000")
        invalid_number = self.client.get("/api/products/?min_price=NaN")
        negative = self.client.get("/api/products/?min_price=-1")
        invalid_range = self.client.get("/api/products/?min_price=4000&max_price=3000")

        self.assertEqual(matching.status_code, 200)
        self.assertEqual([product["name"] for product in matching.data], ["Linen Throw"])
        self.assertEqual(empty.data, [])
        self.assertEqual(invalid_number.status_code, 400)
        self.assertEqual(negative.status_code, 400)
        self.assertEqual(invalid_range.status_code, 400)

    def test_staff_only_settings_endpoint_rejects_customers(self):
        response = self.client.patch("/api/admin/settings/", {"site_name": "Not allowed"}, format="json")
        self.assertEqual(response.status_code, 401)

        staff = User.objects.create_user(username="admin@example.com", email="admin@example.com", password="StrongPassword!42", is_staff=True)
        self.client.force_authenticate(staff)
        response = self.client.patch("/api/admin/settings/", {"site_name": "Live AuraNest"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SiteSettings.current().data["site_name"], "Live AuraNest")
        invalid_shipping = self.client.patch("/api/admin/settings/", {"delivery_fee": "-1"}, format="json")
        self.assertEqual(invalid_shipping.status_code, 400)

    def test_social_links_require_real_platform_profiles_and_allow_unset_values(self):
        staff = User.objects.create_user(username="admin@example.com", email="admin@example.com", password="StrongPassword!42", is_staff=True)
        self.client.force_authenticate(staff)

        valid = self.client.patch("/api/admin/settings/", {
            "social_links": {
                "instagram": "https://www.instagram.com/auranest/",
                "facebook": "",
                "pinterest": "",
                "youtube": "",
            },
            "whatsapp_phone": "+12345678",
        }, format="json")
        generic_homepage = self.client.patch("/api/admin/settings/", {
            "social_links": {"instagram": "https://www.instagram.com/"},
        }, format="json")
        wrong_platform = self.client.patch("/api/admin/settings/", {
            "social_links": {"instagram": "https://www.facebook.com/auranest/"},
        }, format="json")
        invalid_whatsapp_phone = self.client.patch("/api/admin/settings/", {
            "whatsapp_phone": "not a phone number",
        }, format="json")
        missing_country_code = self.client.patch("/api/admin/settings/", {
            "whatsapp_phone": "12345678",
        }, format="json")

        self.assertEqual(valid.status_code, 200)
        self.assertEqual(generic_homepage.status_code, 400)
        self.assertEqual(wrong_platform.status_code, 400)
        self.assertEqual(invalid_whatsapp_phone.status_code, 400)
        self.assertEqual(missing_country_code.status_code, 400)
        self.assertEqual(SiteSettings.current().data["social_links"]["facebook"], "")
        self.assertEqual(SiteSettings.current().data["whatsapp_phone"], "+12345678")

    def test_staff_logo_upload_validates_image_and_saves_to_draft(self):
        staff = User.objects.create_user(username="admin@example.com", email="admin@example.com", password="StrongPassword!42", is_staff=True)
        self.client.force_authenticate(staff)
        image_buffer = BytesIO()
        Image.new("RGB", (80, 40), "white").save(image_buffer, format="PNG")

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            valid_file = SimpleUploadedFile("brand.png", image_buffer.getvalue(), content_type="image/png")
            response = self.client.post("/api/admin/settings/logo/", {"logo": valid_file}, format="multipart")
            logo_url = response.data["draft_settings"]["logo_url"]
            stored_path = Path(media_root) / logo_url.removeprefix(settings.MEDIA_URL)

            self.assertEqual(response.status_code, 201)
            self.assertTrue(logo_url.startswith(settings.MEDIA_URL + "site/logo-"))
            self.assertTrue(stored_path.is_file())
            self.assertEqual(SiteSettings.current().data["logo_url"], "")

        invalid_file = SimpleUploadedFile("brand.png", b"not an image", content_type="image/png")
        invalid = self.client.post("/api/admin/settings/logo/", {"logo": invalid_file}, format="multipart")
        self.assertEqual(invalid.status_code, 400)

    def test_logo_upload_requires_staff_permissions(self):
        response = self.client.post("/api/admin/settings/logo/", {}, format="multipart")
        self.assertEqual(response.status_code, 401)

    def test_django_admin_login_and_store_model_management(self):
        from .models import Category, Order, PaymentTransaction, Product

        unauthenticated = self.client.get("/django-admin/")
        login_page = self.client.get("/django-admin/login/")
        User.objects.create_superuser(username="admin@example.com", email="admin@example.com", password="StrongPassword!42")
        authenticated = self.client.post("/django-admin/login/", {
            "username": "admin@example.com", "password": "StrongPassword!42", "next": "/django-admin/",
        }, follow=True)

        self.assertEqual(unauthenticated.status_code, 302)
        self.assertEqual(login_page.status_code, 200)
        self.assertEqual(authenticated.status_code, 200)
        self.assertEqual(authenticated.request["PATH_INFO"], "/django-admin/")
        self.assertIn(Product, admin.site._registry)
        self.assertIn(Category, admin.site._registry)
        self.assertIn(Order, admin.site._registry)
        self.assertIn(PaymentTransaction, admin.site._registry)
        order = Order.objects.create(
            user=User.objects.get(username="admin@example.com"),
            full_name="Admin test order", email="admin-order@example.com", phone="9876543210",
            address="12 Garden Lane", city="Pune", postal_code="411001", total="3200.00",
            payment_method="cod",
        )
        payment = PaymentTransaction.objects.create(
            order=order, razorpay_payment_id="pay_admin_test", amount=order.total, status="pending",
        )
        order_admin = admin.site._registry[Order]
        payment_admin = admin.site._registry[PaymentTransaction]
        self.assertEqual(
            order_admin.list_display,
            ("id", "user", "name", "phone", "total_amount", "payment_method", "status", "created_at"),
        )
        self.assertEqual(order_admin.list_filter, ("status", "payment_method", "created_at"))
        self.assertEqual(
            payment_admin.list_display,
            ("id", "order", "razorpay_payment_id", "amount", "status", "created_at"),
        )
        self.assertEqual(str(order), f"Order #{order.pk} - {order.user} - Rs.3200.00")
        self.assertEqual(str(payment), "pay_admin_test - Rs.3200.00 - pending")
        orders_page = self.client.get("/django-admin/store/order/")
        payments_page = self.client.get("/django-admin/store/paymenttransaction/")
        self.assertEqual(orders_page.status_code, 200)
        self.assertContains(orders_page, "Admin test order")
        self.assertContains(orders_page, str(order.pk))
        self.assertEqual(payments_page.status_code, 200)
        self.assertContains(payments_page, str(payment.pk))

    def test_django_admin_product_edits_are_returned_by_the_storefront_api(self):
        User.objects.create_superuser(username="admin@example.com", email="admin@example.com", password="StrongPassword!42")
        self.client.post("/django-admin/login/", {"username": "admin@example.com", "password": "StrongPassword!42"})

        saved = self.client.post("/django-admin/store/product/add/", {
            "name": "Admin-managed table lamp",
            "slug": "",
            "category": str(self.category.pk),
            "description": "Catalog content entered by a store administrator.",
            "image": "https://example.com/catalog-lamp.jpg",
            "price": "2500.00",
            "compare_at_price": "",
            "stock": "7",
            "is_visible": "on",
            "is_featured": "on",
            "is_bestseller": "",
            "is_new_arrival": "",
            "badge": "",
            "_save": "Save",
        }, follow=True)
        storefront = self.client.get("/api/storefront/")
        product = next((item for item in storefront.data["products"] if item["name"] == "Admin-managed table lamp"), None)

        self.assertEqual(saved.status_code, 200)
        self.assertIsNotNone(product)
        self.assertEqual(product["image"], "https://example.com/catalog-lamp.jpg")
        self.assertEqual(product["stock"], 7)

    def test_development_cors_allows_localhost_and_loopback_frontends(self):
        localhost = self.client.get("/api/products/", HTTP_ORIGIN="http://localhost:5173")
        loopback = self.client.get("/api/products/", HTTP_ORIGIN="http://127.0.0.1:5173")

        for origin, response in [("http://localhost:5173", localhost), ("http://127.0.0.1:5173", loopback)]:
            if origin in settings.CORS_ALLOWED_ORIGINS:
                self.assertEqual(response.headers["Access-Control-Allow-Origin"], origin)
            else:
                self.assertIsNone(response.headers.get("Access-Control-Allow-Origin"))

    def test_cod_order_reserves_stock_and_sends_confirmation(self):
        response = self.client.post("/api/orders/", {
            "idempotency_key": str(uuid.uuid4()),
            "items": [{"product": self.product.pk, "quantity": 2}],
            "full_name": "Asha Customer", "email": "asha@example.com", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001",
            "payment_method": "cod",
        }, format="json")

        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(response.data["subtotal"], "6400.00")
        self.assertEqual(response.data["shipping_fee"], "0.00")
        self.assertEqual(response.data["total"], "6400.00")
        self.assertEqual(len(mail.outbox), 1)
        payment = PaymentTransaction.objects.get(order_id=response.data["id"])
        self.assertEqual(payment.amount, Decimal("6400.00"))
        self.assertEqual(payment.status, "pending")
        self.assertIsNone(payment.razorpay_order_id)

    def test_order_rejects_insufficient_stock_without_partial_changes(self):
        response = self.client.post("/api/orders/", {
            "idempotency_key": str(uuid.uuid4()),
            "items": [{"product": self.product.pk, "quantity": 5}],
            "full_name": "Asha Customer", "email": "asha@example.com", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001",
            "payment_method": "cod",
        }, format="json")

        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 4)
        self.assertEqual(Order.objects.count(), 0)

    def test_duplicate_cart_lines_cannot_oversell_inventory(self):
        response = self.client.post("/api/orders/", {
            "idempotency_key": str(uuid.uuid4()),
            "items": [{"product": self.product.pk, "quantity": 3}, {"product": self.product.pk, "quantity": 3}],
            "full_name": "Asha Customer", "email": "asha@example.com", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001",
            "payment_method": "cod",
        }, format="json")

        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 4)
        self.assertEqual(Order.objects.count(), 0)

    def test_repeated_checkout_key_returns_the_existing_order_without_reserving_stock_twice(self):
        checkout_key = str(uuid.uuid4())
        payload = {
            "idempotency_key": checkout_key,
            "items": [{"product": self.product.pk, "quantity": 2}],
            "full_name": "Asha Customer", "email": "asha@example.com", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001",
            "payment_method": "cod",
        }

        first = self.client.post("/api/orders/", payload, format="json")
        repeated = self.client.post("/api/orders/", payload, format="json")

        self.assertEqual(first.status_code, 201)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(repeated.data["id"], first.data["id"])
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(PaymentTransaction.objects.filter(order_id=first.data["id"]).count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)

    def test_customer_cart_is_persistent_and_rejects_quantities_above_stock(self):
        customer = User.objects.create_user(username="cart@example.com", email="cart@example.com", password="StrongPassword!42")
        self.client.force_authenticate(customer)

        added = self.client.post("/api/cart/", {"product": self.product.pk, "quantity": 4}, format="json")
        too_many = self.client.patch(f"/api/cart/items/{self.product.pk}/", {"quantity": 5}, format="json")
        persisted = self.client.get("/api/cart/")

        self.assertEqual(added.status_code, 200)
        self.assertEqual(too_many.status_code, 400)
        self.assertEqual(persisted.data[0]["quantity"], 4)
        self.assertEqual(CartItem.objects.filter(user=customer).count(), 1)

    def test_customer_addresses_are_private_to_their_owner(self):
        owner = User.objects.create_user(username="owner@example.com", email="owner@example.com", password="StrongPassword!42")
        other_customer = User.objects.create_user(username="other@example.com", email="other@example.com", password="StrongPassword!42")
        self.client.force_authenticate(owner)
        created = self.client.post("/api/addresses/", {
            "label": "Home", "full_name": "Asha Customer", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001", "is_default": True,
        }, format="json")

        self.assertEqual(created.status_code, 201)
        self.client.force_authenticate(other_customer)
        hidden = self.client.get(f"/api/addresses/{created.data['id']}/")

        self.assertEqual(hidden.status_code, 404)
        self.assertFalse(CustomerAddress.objects.filter(user=other_customer).exists())

    def test_guest_payment_failure_requires_the_matching_checkout_key(self):
        checkout_key = uuid.uuid4()
        order = Order.objects.create(
            full_name="Asha Customer", email="asha@example.com", phone="9876543210",
            address="12 Garden Lane", city="Pune", postal_code="411001", total="3200.00",
            payment_method="razorpay", idempotency_key=checkout_key,
        )
        payment = PaymentTransaction.objects.create(
            order=order, razorpay_order_id="order_test_failure", amount=order.total,
        )
        self.product.stock = 3
        self.product.save(update_fields=["stock"])
        OrderItem.objects.create(order=order, product=self.product, product_name=self.product.name, quantity=1, unit_price=self.product.price)

        forbidden = self.client.post(f"/api/payments/{order.pk}/failure/", {
            "idempotency_key": str(uuid.uuid4()), "reason": "cancelled",
        }, format="json")
        allowed = self.client.post(f"/api/payments/{order.pk}/failure/", {
            "idempotency_key": str(checkout_key), "razorpay_order_id": payment.razorpay_order_id, "reason": "failed",
        }, format="json")
        repeated = self.client.post(f"/api/payments/{order.pk}/failure/", {
            "idempotency_key": str(checkout_key), "razorpay_order_id": payment.razorpay_order_id, "reason": "failed",
        }, format="json")

        self.assertEqual(forbidden.status_code, 404)
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(repeated.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, "cancelled")
        self.assertEqual(order.payment_status, "failed")
        payment.refresh_from_db()
        self.assertEqual(payment.status, "failed")
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 4)

    def test_product_review_requires_a_delivered_purchase(self):
        customer = User.objects.create_user(username="review@example.com", email="review@example.com", password="StrongPassword!42")
        self.client.force_authenticate(customer)

        denied = self.client.post(f"/api/products/{self.product.slug}/reviews/", {"rating": 5, "body": "Lovely."}, format="json")
        order = Order.objects.create(
            user=customer, full_name="Review Customer", email=customer.email, phone="9876543210",
            address="12 Garden Lane", city="Pune", postal_code="411001", total="3200.00",
            payment_method="cod", status="delivered",
        )
        OrderItem.objects.create(order=order, product=self.product, product_name=self.product.name, quantity=1, unit_price=self.product.price)
        allowed = self.client.post(f"/api/products/{self.product.slug}/reviews/", {"rating": 5, "body": "Lovely."}, format="json")

        self.assertEqual(denied.status_code, 403)
        self.assertEqual(allowed.status_code, 201)
        self.assertTrue(ProductReview.objects.filter(user=customer, product=self.product).exists())

    @override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="")
    def test_razorpay_without_test_keys_does_not_create_order_or_reserve_stock(self):
        response = self.client.post("/api/orders/", {
            "idempotency_key": str(uuid.uuid4()),
            "items": [{"product": self.product.pk, "quantity": 1}],
            "full_name": "Asha Customer", "email": "asha@example.com", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001",
            "payment_method": "razorpay",
        }, format="json")

        self.assertEqual(response.status_code, 503)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 4)
        self.assertEqual(Order.objects.count(), 0)

    def test_registration_requires_email_verification_before_login(self):
        payload = {"email": "new@example.com", "password": "VeryStrong!Password937", "first_name": "Asha"}

        response = self.client.post("/api/auth/register/", payload, format="json")
        duplicate = self.client.post("/api/auth/register/", payload, format="json")
        user = User.objects.get(email="new@example.com")
        verification_url = re.search(r"https?://\S+", mail.outbox[0].body).group(0)
        params = parse_qs(urlparse(verification_url).query)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["detail"], "Please check your email to verify your account.")
        self.assertNotIn("access", response.data)
        self.assertFalse(user.is_active)
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(User.objects.filter(email="new@example.com").count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(urlparse(verification_url).path, "/verify-email")
        self.assertEqual(urlparse(verification_url).netloc, "localhost:5173")

        blocked_login = self.client.post("/api/auth/login/", {
            "email": user.email, "password": payload["password"],
        }, format="json")
        self.assertEqual(blocked_login.data["detail"], "Please verify your email first. Check your inbox.")

        verified = self.client.post("/api/verify-email/", {
            "uid": params["uid"][0], "token": params["token"][0],
        }, format="json")
        user.refresh_from_db()
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.data["detail"], "Email verified successfully! You can now login")
        self.assertTrue(user.is_active)

        already_verified = self.client.post("/api/verify-email/", {
            "uid": params["uid"][0], "token": params["token"][0],
        }, format="json")
        login = self.client.post("/api/auth/login/", {
            "email": user.email, "password": payload["password"],
        }, format="json")
        self.assertEqual(already_verified.data["detail"], "Email already verified")
        self.assertEqual(login.status_code, 200)
        self.assertIn("access", login.data)

    def test_login_returns_specific_account_and_password_errors(self):
        unknown = self.client.post("/api/auth/login/", {
            "email": "missing@example.com", "password": "Whatever123!",
        }, format="json")
        user = User.objects.create_user(
            username="login@example.com", email="login@example.com",
            password="VeryStrong!Password937",
        )
        wrong_password = self.client.post("/api/auth/login/", {
            "email": user.email, "password": "WrongPassword123!",
        }, format="json")

        self.assertEqual(unknown.data["detail"], "This mail ID doesn't exist")
        self.assertEqual(wrong_password.data["detail"], "Invalid password")

    def test_verification_rejects_invalid_and_expired_tokens(self):
        user = User.objects.create_user(
            username="verify@example.com", email="verify@example.com",
            password="VeryStrong!Password937", is_active=False,
        )
        uid = urlsafe_base64_encode(str(user.pk).encode())
        token = default_token_generator.make_token(user)

        invalid = self.client.post("/api/verify-email/", {
            "uid": uid, "token": "invalid-token",
        }, format="json")
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            expired = self.client.post("/api/verify-email/", {
                "uid": uid, "token": token,
            }, format="json")

        user.refresh_from_db()
        self.assertEqual(invalid.data["detail"], "Invalid or expired verification link")
        self.assertEqual(expired.data["detail"], "Invalid or expired verification link")
        self.assertFalse(user.is_active)

    def test_resend_verification_has_same_response_without_mailing_verified_users(self):
        user = User.objects.create_user(
            username="resend@example.com", email="resend@example.com",
            password="VeryStrong!Password937", is_active=False,
        )
        verified_user = User.objects.create_user(
            username="verified@example.com", email="verified@example.com",
            password="VeryStrong!Password937",
        )
        unknown = self.client.post("/api/resend-verification/", {
            "email": "missing@example.com",
        }, format="json")
        existing = self.client.post("/api/resend-verification/", {
            "email": user.email,
        }, format="json")
        verified = self.client.post("/api/resend-verification/", {
            "email": verified_user.email,
        }, format="json")

        self.assertEqual(unknown.status_code, existing.status_code)
        self.assertEqual(unknown.data, existing.data)
        self.assertEqual(verified.data, unknown.data)
        self.assertEqual(
            existing.data["detail"],
            "If this email is registered and not verified, a verification link has been sent",
        )
        self.assertEqual(len(mail.outbox), 1)

    def test_password_reset_link_changes_password_and_does_not_disclose_unknown_email(self):
        user = User.objects.create_user(username="reset@example.com", email="reset@example.com", password="OldStrong!Password937")
        unknown = self.client.post("/api/auth/password-reset/", {"email": "missing@example.com"}, format="json")
        response = self.client.post("/api/auth/password-reset/", {"email": user.email}, format="json")
        reset_url = re.search(r"https?://\S+", mail.outbox[0].body).group(0)
        params = parse_qs(urlparse(reset_url).query)

        self.assertEqual(unknown.data, response.data)
        self.assertEqual(len(mail.outbox), 1)
        changed = self.client.post("/api/auth/password-reset/confirm/", {
            "uid": params["uid"][0], "token": params["token"][0], "password": "NewStrong!Password937",
        }, format="json")

        self.assertEqual(changed.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewStrong!Password937"))

    @override_settings(RAZORPAY_KEY_SECRET="test-secret")
    def test_payment_signature_is_verified_before_marking_order_paid(self):
        order = Order.objects.create(
            full_name="Asha Customer", email="asha@example.com", phone="9876543210",
            address="12 Garden Lane", city="Pune", postal_code="411001", total="3200.00",
            payment_method="razorpay", idempotency_key=uuid.uuid4(),
        )
        order.razorpay_order_id = "order_test_123"
        order.save(update_fields=["razorpay_order_id"])
        payment = PaymentTransaction.objects.create(order=order, razorpay_order_id=order.razorpay_order_id, amount=order.total)
        payment_id = "pay_test_123"
        signature = hmac.new(b"test-secret", b"order_test_123|pay_test_123", hashlib.sha256).hexdigest()

        response = self.client.post(f"/api/payments/{order.pk}/verify/", {
            "idempotency_key": str(order.idempotency_key),
            "razorpay_order_id": order.razorpay_order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature,
        }, format="json")

        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")
        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")
        self.assertEqual(payment.razorpay_payment_id, payment_id)
        self.assertEqual(payment.razorpay_signature, signature)
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(RAZORPAY_KEY_SECRET="")
    def test_payment_verification_fails_clearly_without_a_configured_secret(self):
        order = Order.objects.create(
            full_name="Asha Customer", email="asha@example.com", phone="9876543210",
            address="12 Garden Lane", city="Pune", postal_code="411001", total="3200.00",
            payment_method="razorpay", idempotency_key=uuid.uuid4(),
        )
        payment = PaymentTransaction.objects.create(order=order, razorpay_order_id="order_test_missing_secret", amount="3200.00")

        response = self.client.post(f"/api/payments/{order.pk}/verify/", {
            "idempotency_key": str(order.idempotency_key),
            "razorpay_order_id": payment.razorpay_order_id,
            "razorpay_payment_id": "pay_test_123",
            "razorpay_signature": hmac.new(b"", b"order_test_missing_secret|pay_test_123", hashlib.sha256).hexdigest(),
        }, format="json")

        self.assertEqual(response.status_code, 503)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, "pending")

    @override_settings(RAZORPAY_KEY_ID="rzp_test_key", RAZORPAY_KEY_SECRET="test-secret")
    @patch("razorpay.Client")
    def test_razorpay_order_is_reused_without_duplicate_gateway_transactions(self, razorpay_client):
        order = Order.objects.create(
            full_name="Asha Customer", email="asha@example.com", phone="9876543210",
            address="12 Garden Lane", city="Pune", postal_code="411001", total="3200.00",
            payment_method="razorpay", idempotency_key=uuid.uuid4(),
        )
        razorpay_client.return_value.order.create.return_value = {
            "id": "order_test_reused", "amount": 320000, "currency": "INR",
        }
        payload = {"idempotency_key": str(order.idempotency_key)}

        first = self.client.post(f"/api/payments/{order.pk}/create/", payload, format="json")
        repeated = self.client.post(f"/api/payments/{order.pk}/create/", payload, format="json")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(first.data["razorpay_order_id"], "order_test_reused")
        self.assertEqual(repeated.data["razorpay_order_id"], "order_test_reused")
        self.assertEqual(razorpay_client.return_value.order.create.call_count, 1)
        self.assertEqual(PaymentTransaction.objects.filter(order=order).count(), 1)

    @override_settings(RAZORPAY_KEY_ID="rzp_test_key", RAZORPAY_KEY_SECRET="test-secret")
    @patch("razorpay.Client")
    def test_razorpay_checkout_persists_order_and_verified_payment(self, razorpay_client):
        checkout_key = uuid.uuid4()
        razorpay_client.return_value.order.create.return_value = {
            "id": "order_test_checkout", "amount": 320000, "currency": "INR",
        }
        created = self.client.post("/api/orders/", {
            "idempotency_key": str(checkout_key),
            "items": [{"product": self.product.pk, "quantity": 1}],
            "full_name": "Asha Customer", "email": "asha@example.com", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001",
            "payment_method": "razorpay",
        }, format="json")
        order = Order.objects.get(pk=created.data["id"])
        gateway_order = self.client.post(
            f"/api/payments/{order.pk}/create/",
            {"idempotency_key": str(checkout_key)},
            format="json",
        )
        payment_id = "pay_test_checkout"
        signature = hmac.new(
            b"test-secret",
            f"{gateway_order.data['razorpay_order_id']}|{payment_id}".encode(),
            hashlib.sha256,
        ).hexdigest()
        verified = self.client.post(
            f"/api/payments/{order.pk}/verify/",
            {
                "idempotency_key": str(checkout_key),
                "razorpay_order_id": gateway_order.data["razorpay_order_id"],
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature,
            },
            format="json",
        )

        self.assertEqual(created.status_code, 201)
        self.assertEqual(gateway_order.status_code, 200)
        self.assertEqual(verified.status_code, 200)
        order.refresh_from_db()
        payment = PaymentTransaction.objects.get(order=order)
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(payment.status, "paid")
        self.assertEqual(payment.razorpay_order_id, "order_test_checkout")
        self.assertEqual(payment.razorpay_payment_id, payment_id)
        self.assertEqual(payment.razorpay_signature, signature)

    def test_coupon_discount_is_applied_and_usage_limit_is_enforced(self):
        coupon = Coupon.objects.create(code="HOME10", discount_type="percent", discount_value="10", usage_limit=1)
        payload = {
            "idempotency_key": str(uuid.uuid4()),
            "items": [{"product": self.product.pk, "quantity": 1}],
            "full_name": "Asha Customer", "email": "asha@example.com", "phone": "9876543210",
            "address": "12 Garden Lane", "city": "Pune", "postal_code": "411001",
            "payment_method": "cod", "coupon_code": "home10",
        }

        first_order = self.client.post("/api/orders/", payload, format="json")
        repeated_order = self.client.post("/api/orders/", {**payload, "idempotency_key": str(uuid.uuid4())}, format="json")

        self.assertEqual(first_order.status_code, 201)
        self.assertEqual(first_order.data["discount_amount"], "320.00")
        self.assertEqual(first_order.data["shipping_fee"], "199.00")
        self.assertEqual(first_order.data["total"], "3079.00")
        self.assertEqual(repeated_order.status_code, 400)
        coupon.refresh_from_db()
        self.assertEqual(coupon.uses, 1)

    def test_draft_settings_are_previewable_only_by_staff_and_publish_on_command(self):
        staff = User.objects.create_user(username="admin@example.com", email="admin@example.com", password="StrongPassword!42", is_staff=True)
        self.client.force_authenticate(staff)
        draft = {"site_name": "Draft AuraNest"}

        response = self.client.post("/api/admin/settings/draft/", draft, format="json")
        preview = self.client.get("/api/storefront/?preview=1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(preview.data["settings"]["site_name"], "Draft AuraNest")
        self.assertEqual(SiteSettings.current().data.get("site_name"), "AuraNest")
        self.client.force_authenticate(user=None)
        forbidden_preview = self.client.get("/api/storefront/?preview=1")
        self.assertEqual(forbidden_preview.status_code, 403)
        self.client.force_authenticate(staff)
        published = self.client.post("/api/admin/settings/publish/", {}, format="json")
        self.assertEqual(published.status_code, 200)
        self.assertEqual(SiteSettings.current().data["site_name"], "Draft AuraNest")

    def test_staff_order_status_change_sends_customer_notification(self):
        order = Order.objects.create(
            full_name="Asha Customer", email="asha@example.com", phone="9876543210",
            address="12 Garden Lane", city="Pune", postal_code="411001", total="3200.00",
            payment_method="cod",
        )
        staff = User.objects.create_user(username="admin@example.com", email="admin@example.com", password="StrongPassword!42", is_staff=True)
        self.client.force_authenticate(staff)

        response = self.client.patch(f"/api/admin/orders/{order.pk}/", {"status": "shipped"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "shipped")
        self.assertEqual(len(mail.outbox), 1)


class SeedStoreCommandTests(TestCase):
    def test_seed_command_creates_exact_catalog_and_is_idempotent(self):
        call_command("seed_store", stdout=StringIO())
        haven = Product.objects.get(slug="haven-lounge-chair")
        self.assertIn("images.pexels.com/photos/39712412/", haven.image)
        haven.image = "https://images.unsplash.com/photo-1567538096630-e0c55bd6374c?auto=format&fit=crop&w=1000&q=85"
        haven.save(update_fields=["image"])
        store_settings = SiteSettings.objects.get(pk=1)
        store_settings.data["primary_color"] = "#59624b"
        store_settings.data["social_links"] = {"instagram": "https://www.instagram.com/"}
        store_settings.save(update_fields=["data"])
        about_page = SitePage.objects.get(slug="about")
        about_page.content = "AuraNest is a considered collection of objects for everyday living. We believe home is not a finished thing, but a feeling you make — slowly, thoughtfully, and entirely your own.\n\nWe seek out thoughtful materials, enduring forms, and the makers who give each piece its character. Nothing here is chosen in a hurry."
        about_page.save(update_fields=["content"])
        call_command("seed_store", stdout=StringIO())
        haven.refresh_from_db()
        self.assertIn("images.pexels.com/photos/39712412/", haven.image)
        seeded_settings = SiteSettings.objects.get(pk=1).data
        self.assertEqual(seeded_settings["primary_color"], "#A67C2E")
        self.assertEqual(SiteSettings.objects.get(pk=1).data["social_links"]["instagram"], "")
        self.assertTrue(any(link["url"] == "/contact" for link in seeded_settings["navigation_links"]))
        self.assertIn("chosen to make daily life", SitePage.objects.get(slug="about").content)

        haven.image = "https://cdn.example.com/custom-chair.jpg"
        haven.save(update_fields=["image"])
        call_command("seed_store", stdout=StringIO())
        haven.refresh_from_db()
        self.assertEqual(haven.image, "https://cdn.example.com/custom-chair.jpg")

        expected_categories = [
            "Furniture",
            "Lighting",
            "Home Décor",
            "Kitchen & Dining",
            "Bedroom",
            "Storage & Organization",
        ]
        categories = list(Category.objects.order_by("position"))
        self.assertEqual([category.name for category in categories], expected_categories)
        self.assertEqual(Product.objects.count(), 48)
        self.assertEqual(
            Product.objects.values_list("slug", flat=True).distinct().count(),
            48,
        )
        self.assertTrue(Product.objects.filter(is_featured=True).exists())
        self.assertTrue(Product.objects.filter(is_bestseller=True, badge="Bestseller").exists())

        for category in categories:
            self.assertEqual(category.products.count(), 8, category.name)

        response = APIClient().get("/api/products/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 48)
        self.assertEqual(
            {product["category_name"] for product in response.data},
            set(expected_categories),
        )
