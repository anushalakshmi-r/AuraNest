# AuraNest — Home & Living

AuraNest is a React + Tailwind storefront backed by a Django REST Framework API and MySQL. Customer-facing catalog and page content is read from the database; the admin API publishes product, category, page, order, and appearance changes immediately.

## Requirements

- Node.js 20+
- Python 3.11–3.14 (use a Python version supported by `mysqlclient`)
- MySQL 8+

## Local setup

1. Create a MySQL database and user, for example:

   ```sql
   CREATE DATABASE auranest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'auranest'@'localhost' IDENTIFIED BY 'use-a-strong-password';
   GRANT ALL PRIVILEGES ON auranest.* TO 'auranest'@'localhost';
   ```

2. Copy `.env.example` to `.env` and set a unique `DJANGO_SECRET_KEY`, the database credentials, allowed hosts, and (optionally) email and Razorpay test credentials.
3. Set up and start Django:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py seed_store
   python manage.py createsuperuser
   python manage.py runserver
   ```

4. In a second terminal, install and start the storefront:

   ```powershell
   npm install
   npm run build
   npm run dev
   ```

   The Django server serves the built storefront at `http://localhost:8000`; the Vite development server at `http://localhost:5173` proxies `/api` requests to Django.

If MySQL reports `Access denied ... (using password: NO)`, `DB_PASSWORD` was empty when Django started. Set it in the project `.env` to the password for the configured MySQL user; an empty shell variable now falls back to `.env`. Confirm MySQL is running and that the configured user can access `DB_NAME`, then rerun `python manage.py migrate`.

The AuraNest storefront dashboard is at `http://localhost:5173/admin` in development and requires a staff account. Django's built-in administration is at `http://localhost:8000/django-admin/`; it requires a Django superuser. In a single-service deployment, the storefront dashboard uses `/admin/` and Django's built-in administration remains at `/django-admin/`. Create a superuser with `python manage.py createsuperuser` if the database has none. No default admin password is shipped.

## Environment

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django signing key (takes precedence over `DJANGO_SECRET_KEY`) |
| `DEBUG` | Debug mode; set to `False` in production (takes precedence over `DJANGO_DEBUG`) |
| `ALLOWED_HOSTS` | Comma-separated hostnames; `RENDER_EXTERNAL_HOSTNAME` is also allowed |
| `DATABASE_URL` | PostgreSQL connection URL for deployment; without it, explicit local `DB_ENGINE` settings are preserved or SQLite is used |
| `DJANGO_SECRET_KEY` | Django signing key; use a long random secret in production |
| `DJANGO_DEBUG` | Debug mode (`False` in production) |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated backend hostnames |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | MySQL connection |
| `DB_ENGINE` | Database backend; keep MySQL in deployments, use `django.db.backends.sqlite3` for isolated local tests |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | Razorpay test/live credentials; signatures are verified by the API |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | SMTP delivery for account and order messages |
| `FRONTEND_URL` | Allowed CORS origin and password-reset link origin |
| `VITE_API_URL` | Optional frontend API base URL; defaults to `/api` |

Logo uploads are available in the storefront admin under **Customize**. Choose an image (PNG, JPEG, or WebP, up to 5 MB), preview the saved draft, then publish it with the other storefront settings. Social profile links for Instagram, Facebook, Pinterest, and YouTube are configurable there; leave them blank until the real AuraNest profile URLs are available. Set WhatsApp's business phone in international format beginning with `+` and including the country code; the storefront generates a `wa.me` link from the number. Missing profiles stay visible as disabled icons, not placeholder links. In development, Django serves uploads under `/media/` when `DEBUG=True`, and Vite proxies that path to the API. In production, configure durable media storage and serve `/media/` through the deployment’s media host.

For production, build the React storefront with `npm ci && npm run build`, then install Python requirements, run `python manage.py collectstatic --noinput`, and apply migrations. Render's Python native runtime includes Node.js and npm for this combined build. Django serves the storefront and collected assets from the same service through WhiteNoise; configure Gunicorn with `config.wsgi:application`. Set HTTPS, configure PostgreSQL through `DATABASE_URL`, SMTP and payment credentials, and use `DEBUG=False`. Configure durable media storage for uploaded logos and protect the Django admin and secrets appropriately.

## Database structure

- `auth_user` (Django): customer and staff identities; staff/superuser permissions guard management endpoints.
- `store_sitesettings`: singleton JSON object for branding, published configuration, and previewable draft settings.
- `store_category`, `store_product`: categories, product content, visibility, pricing, and stock.
- `store_sitepage`: editable About, Privacy, and Terms page content.
- `store_coupon`: coupon validity, limits, and percentage/fixed discounts.
- `store_order`, `store_orderitem`: customer delivery details, order/payment status, applied discounts, and immutable item-price snapshots.
- `store_customeraddress`, `store_cartitem`, `store_wishlistitem`: customer-owned saved addresses, persistent carts, and wishlists.
- `store_productreview`, `store_paymenttransaction`: verified-purchase reviews and auditable Razorpay transaction state.
- `store_contactmessage`: customer contact submissions.

`python manage.py seed_store` inserts six catalog categories and 48 products (eight per category) with public Unsplash/Pexels image URLs, stock, pricing, and featured/bestseller labels. It is safe to rerun: seed records are looked up by slug, and the command only refreshes a product image when it still matches the previous seeded URL. It also shortens the original seeded About copy and updates unchanged default brand colors/social-homepage values; administrator-edited content is preserved. Seeding does not create an administrator or set a shared password.

## API overview

- Public: `GET /api/storefront/`, `/api/products/`, `/api/products/<slug>/`, `/api/categories/`, `/api/pages/<slug>/`; `POST /api/auth/register/`, `/api/auth/login/`, `/api/auth/password-reset/`, `/api/auth/password-reset/confirm/`, `/api/orders/`, `/api/contact/`, `/api/coupons/validate/`; `GET /api/orders/track/?number=...&email=...`.
- Customer (JWT required): `/api/account/profile/`, `/api/addresses/`, `/api/cart/`, `/api/cart/merge/`, `/api/cart/items/<product-id>/`, `/api/wishlist/`, `/api/wishlist/<product-id>/`, `/api/orders/mine/`, and `/api/products/<slug>/reviews/` (review submission requires a delivered purchase).
- Checkout: `POST /api/orders/` accepts an `idempotency_key` UUID to prevent duplicate orders. Shipping is calculated from the published delivery fee and free-shipping threshold; coupon discounts are applied before shipping.
- Payments: `POST /api/payments/<order-uuid>/create/`, `/verify/`, and `/failure/`. Payment operations require the customer JWT or the matching guest checkout `idempotency_key`. Configure Razorpay test keys before using the Razorpay option. COD is also supported.
- Staff-only: `/api/admin/dashboard/`, `/api/admin/customers/`, `/api/admin/settings/`, `/api/admin/settings/draft/`, `/api/admin/settings/publish/`, `/api/admin/settings/reset/`, `/api/admin/settings/logo/` (multipart `logo` image upload), `/api/admin/products/`, `/api/admin/categories/`, `/api/admin/coupons/`, `/api/admin/orders/<uuid>/`, and `/api/admin/pages/<slug>/`. Every management API requires an authenticated staff user. Draft settings are only returned by `/api/storefront/?preview=1` to an authenticated staff account.

## Validation

Run `npm run build` for the production frontend build. After installing Python dependencies and configuring MySQL, run `python manage.py check` and `python manage.py test`. The API tests can also run without a MySQL service using:

```powershell
$env:DB_ENGINE = "django.db.backends.sqlite3"
$env:DB_NAME = ":memory:"
python manage.py test store
```
