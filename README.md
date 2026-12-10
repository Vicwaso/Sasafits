# SASA FITS LINE

Full source for a React storefront and staff workspace with a Django API and database models. Customer checkout requires no customer account. The shop, staff interface and API are served under one domain in production.

## Upload to a host

For Cloudflare hosting without a VPS, see [CLOUDFLARE.md](CLOUDFLARE.md). Workers Builds deploys the Django container directly from GitHub, with PlanetScale PostgreSQL for persistent data.

Read [HOSTING.md](HOSTING.md). The host release uses Docker Compose with PostgreSQL, Redis, a background worker, automatic schema migrations, daily local database backups and Caddy HTTPS. The Dockerfile builds the frontend into the application image. You do not upload a SQLite file or run a separate Vite server in production.

The existing chatgpt.site publication is an independent preview. It has no deployed Django/PostgreSQL service. The host package is designed to replace that preview with the database-backed deployment on your own domain.

## Branding and SEO

Draft 4 styling uses your supplied v2 logos and palette, Playfair Display with DM Sans, rounded product images and softer copy. SEO is implemented in Django and React: clean URLs, initial HTML metadata, product schema, sitemap and private-page exclusions. Read [SEO.md](SEO.md) before enabling indexing on the final domain.

## Local development

Create a Python virtual environment and install requirements.txt. Then run:

    python manage.py migrate
    python manage.py runserver 127.0.0.1:8000

In another terminal, install the locked frontend dependencies with pnpm install and run pnpm dev. Vite proxies /api to Django. The local API uses SQLite unless DATABASE_URL is supplied; production requires PostgreSQL. Run python manage.py seed_demo only when you intentionally want sample local data. Never run it against a real shop.

Demo fallback is disabled by default. To intentionally build a standalone sample preview, set VITE_DEMO_MODE=true before the frontend build. Never set that variable for your host release. A server outage in the production build shows an unavailable message and never creates a simulated order.

## Staff

Open /staff or /#/staff on the same domain. There is no customer-facing admin link. Create staff with python manage.py create_staff USERNAME --role super (or sales, inventory, dispatcher, rider, accountant). Passwords are entered interactively. Super admin creation requires verified authenticator setup; there are no default passwords.

The server checks roles for every staff endpoint. Production super admin sign-in requires TOTP. The separate native Django control room is at the generated ADMIN_PATH in the host's private .env and requires the authenticated super admin session.

## Core features

Variant inventory, audited restocking, 15-minute reservations, server-calculated prices, delivery fee snapshots, M-Pesa STK initiation/callback handling, full-pay or delivery-fee-first COD, order tokens, verified phone lookup, stock alerts, notification outbox, rider assignment, delivery collection, returns/restocking, refund request records, reports, CSV export, printable order summaries and light/dark mode are included.

M-Pesa callbacks must match the checkout and phone, provide receipt metadata and pass a Daraja status query. Duplicate payment confirmation is idempotent. Mismatches and late payments go to staff review. Unpaid orders cannot dispatch. Delivery fees are non-refundable under Draft 3. No automated reversal is performed.

SMS supports Africa's Talking or an authenticated HTTPS adapter. The worker sends messages and expires unpaid reservations. Credentials and provider end-to-end acceptance tests are required before live use.

## Business configuration

Use real stock/photos/measurements, approved location fees, contact information and policy details. Production starts with checkout closed. Run check_host --launch before enabling real trading; see HOSTING.md for the exact steps. Provider accounts, a domain and a Docker-capable host must be supplied by the owner.

Later optional features in the source plan are not claimed as complete: scheduled drops, bundles, loyalty/referrals, photo reviews, eTIMS integration, automatic refunds, social feeds/pixels, typo-tolerant multilingual search and a cloud-upload UI require separate work. Product photos currently use HTTPS URLs from your chosen image host.

## Checks and release

    python manage.py check
    python manage.py test shop
    pnpm build
    python scripts/build_release.py

See VERIFICATION.md for the checks performed and the remaining host acceptance tests. Do not include .env, database files, customer data, node_modules or private credentials in an upload archive.
