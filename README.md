# SASA FITS LINE

A React/Vite storefront and staff workspace backed by Django REST Framework. PostgreSQL is the production database; SQLite supports convenient single-user local development. The private Sites publication is a **storefront preview**, with browser-local test orders. It does not host Django.

## Run on this computer

From PowerShell in this directory:

```powershell
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py seed_demo
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

In another terminal:

```powershell
pnpm dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to Django. If the API is unreachable, the storefront explicitly switches to a sample collection and browser-local test orders. Existing live orders still require the API. No real money moves in test mode.

For a fresh machine, use Python 3.12+ and Node 22+, create a virtual environment, install `requirements.txt`, then run `pnpm install`. Package versions used here are in `requirements-lock.txt` and `pnpm-lock.yaml`.

## Staff access

There is no staff link in the customer shop. Open `http://127.0.0.1:5173/#/staff` directly. Every staff API checks the server-side role; a hidden URL is not the security boundary.

Create staff interactively, with no default or committed passwords:

```powershell
..\.venv\Scripts\python.exe manage.py create_staff victor --role super
..\.venv\Scripts\python.exe manage.py create_staff sales --role sales
..\.venv\Scripts\python.exe manage.py create_staff rider --role rider
```

Roles: super, sales, inventory, dispatcher, rider, accountant. Super admin setup requires an authenticator enrollment and verifies its first code. Staff sessions last 30 minutes. Production super admin sessions require TOTP. The native Django control room at `/<ADMIN_PATH>/` is super-admin-only and in production requires signing in through the staff API with TOTP first. Use the same API origin when opening the control room so the session cookie is available.

Sales can view orders and manually match verified merchant-statement payments. Inventory staff edit products and adjust stock with a reason. Dispatchers assign riders and dispatch paid orders. Riders see only assigned orders and collect an exact balance before marking delivered. Accountants have read-only payments, reports and CSV exports. Super admin manages fees, roles, blocked phones, promotions, expenses and refund records.

## Implemented commerce rules

- Price, discounts, active area and stock checked server-side; browser totals are never trusted.
- Variant stock uses a consistent sorted row-lock order within transactions. PostgreSQL is required for concurrent production checkout; SQLite does not provide these row locks.
- Placing an order reserves stock for 15 minutes. Pending reservations count against availability but do not reduce physical stock.
- Full M-Pesa payment or the COD delivery fee confirms the order and deducts stock once. Repeated callbacks are idempotent. Late, mismatched and extra payments go to review.
- Fees, prices, cost and item descriptions are snapshotted per order. Existing orders do not change when prices change.
- Unpaid orders cannot dispatch. Riders must be assigned. Delivery requires an exact outstanding balance and a collection reference.
- Cancellation and return transitions restore stock once and record an audit entry. Money is not automatically refunded.
- Guest order tokens are unguessable and required for order APIs. Cross-device lookup requires a verified SMS code. SMS codes expire in five minutes, have five attempts and a request cooldown.
- Back-in-stock requests, stock adjustment history, notification outbox, staff activity log, print order summary, reports and CSV export are included.

## M-Pesa and SMS setup

Copy the variable names from `.env.example` into your deployment environment. The development Django process reads the environment directly, not `.env` automatically. Docker Compose reads `.env`.

`PAYMENT_MODE=test` exposes an explicitly labelled payment simulator **only with DEBUG=1**. `sandbox` and `live` use Safaricom Daraja. Set consumer key/secret, shortcode, passkey and a reachable HTTPS `MPESA_CALLBACK_BASE`. This adapter is for **CustomerPayBillOnline**; confirm your merchant account's transaction type before activating a till account.

The STK response is only initiation. The per-payment callback URL includes an unguessable secret; callbacks must match the checkout, phone and receipt metadata and pass a Daraja STK status query before confirmation. This is an extra check, not an assertion that Daraja signs callbacks. Exercise provider failure, timeout, wrong PIN, duplicate and late callbacks in Safaricom sandbox before live use. The customer refresh button reads the recorded server state. Manual receipt matching requires staff to verify the actual merchant statement. Automatic reconciliation of missing callback metadata and automated M-Pesa reversals are not implemented.

For SMS configure an HTTPS adapter endpoint accepting `{to, message, idempotency_key}` and an Authorization bearer token. Your adapter connects to your chosen SMS/WhatsApp vendor. `send_notifications` processes the durable outbox and retries up to five times. It does not pretend to send when no provider is configured.

Schedule on your backend host:

```text
Every minute: python manage.py expire_reservations
Every minute: python manage.py send_notifications
Daily: pg_dump --format=custom ... > encrypted-backed-up-location
```

Backups, scheduler, TLS, database credentials, SMS provider and monitoring require host setup. Do not store database dumps or credentials in this repository. Perform a restore exercise and use a shared cache/edge rate limiter before multi-worker public traffic (default Django throttling is process-local).

## Production deployment

The Dockerfile runs the Django API with Gunicorn; `compose.yaml` supplies PostgreSQL. Set `DEBUG=0`, a random Django key, allowed hosts and explicit HTTPS frontend origins, non-test payment mode and provider credentials. Run migrations and collectstatic as a release step. Place the API behind HTTPS. Build React with `VITE_API_URL=https://your-api-host` and publish `dist/`; preferably reverse-proxy both under the same origin for session/CSRF compatibility. A cross-site API needs an explicit cookie/SameSite strategy rather than broadly enabling cookies.

For containers: `docker compose run --rm api python manage.py migrate`, then create staff and start the API. Do not load demo data into production.

The Sites manifest intentionally declares only static output. The Django API, DB, notification workers and backups must run on a Python-capable host such as an existing server or container platform. No hosting subscription or external credentials have been purchased or assumed.

## Required owner inputs before opening the shop

1. Real product stock, buying costs, photos and measurements. Current catalogue is sample data; garment imagery is from Unsplash and not proof of owned stock.
2. Confirmed Nairobi locations and rates; current fees and delivery estimates are provisional.
3. Shop phone/WhatsApp, email, address, opening hours and social handles.
4. Exchange window and accepted door payment methods. The delivery fee is non-refundable as specified in Draft 3. Remaining policy details explicitly await approval and must be finalized before collecting customer orders.
5. Merchant credentials, SMS vendor and production API/database host.
6. Privacy controller/retention details and any applicable tax/eTIMS setup. No tax-compliance claim is made by this software.

## Scope still requiring separate integration or business approval

This is an implemented core system, not a claim that every suggested future feature in the plan is live. Scheduled drops, bundles, automatic abandoned-cart messaging, photo reviews, loyalty/referrals, gift features, social feeds/pixels, typo-tolerant multilingual search, image-upload/cloud-storage UI, automatic refunds, financial cash settlement across riders, eTIMS invoices, expense entry UI, built-in backup hosting and PWA offline installation are not included. Product photos accept HTTPS cloud URLs. Promotions, expenses and refund records can be managed through the super admin control room; their rules and operational verification remain the owner's responsibility.

## Verification

```powershell
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py test shop
pnpm build
```

Tests cover reservation availability, duplicate cart rows, authoritative prices, COD deposit/balance rules, duplicate payment idempotency, late and mismatched payments, delivery fee snapshots, cancellation/restocking, dispatch/payment gating, role restrictions, rider isolation, order token privacy, SMS lookup and CSRF login. PostgreSQL concurrent transaction tests, live Daraja/SMS delivery and real-device low-end Android/iPhone testing remain deployment acceptance checks.
