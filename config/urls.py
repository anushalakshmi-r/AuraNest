from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path, re_path
from rest_framework_simplejwt.views import TokenRefreshView
from config.views import frontend
from store.views import LoginView, PasswordResetConfirmView, PasswordResetRequestView, RegisterView

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/auth/register/", RegisterView.as_view(), name="register"),
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/password-reset/", PasswordResetRequestView.as_view(), name="password_reset"),
    path("api/auth/password-reset/confirm/", PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("api/", include("store.urls")),
    path("", frontend, name="frontend"),
    re_path(r"^(?!api/|django-admin/|static/|media/).+$", frontend, name="frontend-route"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
