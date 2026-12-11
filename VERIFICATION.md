# Host package verification

Verified locally on 28 October 2026, Africa/Nairobi.

Passed:

- Django system check: no issues.
- 41 backend tests, including guest checkout without account creation, server-rendered SEO, canonical redirects, product schema, sitemap filtering, private-page noindex, stock/payment rules, staff permissions, order privacy, closed checkout, empty catalogue, health failures, same-origin frontend delivery and SMS provider response handling.
- Production frontend build: succeeds; no sample catalogue chunk is included.
- Python compilation for config, shop and deployment scripts.
- Compose YAML parsing and structural checks for all seven services, private PostgreSQL/Redis, persistent database volume and migration dependency order.
- Environment initializer: creates random secrets, rejects malformed/example domains, refuses to overwrite an existing environment file.
- Production settings: reject a missing database URL or SQLite; accept PostgreSQL configuration.
- Isolated Edge browser smoke test against the actual Django server with a fresh SQLite database: same-origin storefront/API, empty real catalogue, closed checkout, connected staff login form, dark mode, outage screen without sample fallback and no JavaScript runtime errors.
- Release ZIP has a file checksum manifest, excludes local databases/secrets and passes archive integrity checking.

Not yet verified:

- This computer has no Docker engine, PostgreSQL server or Redis server installed. Container build/startup, PostgreSQL concurrency, Redis connectivity, Caddy certificate issuance and pg_dump/pg_restore execution require a Docker-capable host test.
- No host/domain, real stock/fees or merchant/SMS credentials have been supplied. Real Daraja callbacks, paid messages, delivery operations, tax setup and business policy approval have not been accepted for live trading.
- Daily backups are configured to a private local server folder. Off-server encrypted copying and a restore exercise must be arranged by the owner or host administrator.

The package is prepared for upload/configuration; this report does not claim that an unchosen host or live payment account has already been commissioned.

## Draft 4 / v2 update

The supplied v2 brand assets and palette are applied to the storefront and staff screens. Browser checks pass at 360px, 390px, 768px and 1440px, including dark mode, clean product links, direct refresh, legacy hash links, guest checkout, connected staff sign-in, initial HTML metadata, product schema and sitemap. No JavaScript runtime errors were detected. The social share card and light/dark brand views were visually inspected. Catalogue illustrations are preview imagery, not photos of real stock.

The host package uses the production dist build with demo fallback disabled. The separately published visual preview uses the out build in preview mode, remains noindex and has no Django/PostgreSQL backend. SEO indexing and real content should be activated on the final domain as documented in SEO.md.

Mobile bottom navigation now uses fixed cream (#FAF3EC) and wine (#5E2A3A) in both themes. A focused browser check confirmed identical background, border and icon/label colours before and after toggling dark mode.

Removed the customer-facing preview banner and illustration placeholder captions at the owner’s request. Test-payment controls and production checkout protections remain in place.

Delivery policy updated: all deliveries within Nairobi are same day. The new migration updates existing location timing without changing fees. The API and staff screens keep the timing consistent, and the public delivery page and metadata state the same policy.

Configured the owner-supplied WhatsApp destination. Browser checks confirmed the floating, contact and product-order buttons target the correct chat, preserve their contextual messages, and do not display the number as page text. Tests captured links locally; no WhatsApp messages were sent.

## Checkout update, 10 December 2026

Delivery areas can be searched during checkout. A separate recipient address sets the delivery fee and the address shown to staff and riders. Turning off the alternate M-Pesa number restores the buyer's phone as the payment destination. Customers can resend the verification code after the existing cooldown.

Verified the production build, all 41 Django tests and the migration check. A 360px Edge test against local Django covered guest checkout, recipient fees and address, SMS verification and the resend cooldown, resetting the M-Pesa number, test payment, tracking and the staff sign-in screen. The test used a separate sample database and the local test-payment mode.

## Storefront copy and layout, 11 December 2026

The storefront uses direct copy, a simpler homepage, and catalogue cards that omit sample artwork. Uploaded product photos still appear in the homepage feature, cards, and product gallery. Product markup and social previews also avoid the sample images.

Production and preview builds succeeded. All 41 Django tests passed. Edge checks at 360px, 768px and 1440px covered overflow, product photos, product selection, the bag and a simulated order.
