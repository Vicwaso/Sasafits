# Cloudflare deployment for SASA FITS LINE

Cloudflare Workers routes `shop.sasafits.co.ke` to the Django container. Cloudflare builds the existing Dockerfile from GitHub. PlanetScale PostgreSQL stores orders, stock, staff accounts, and the shared application cache. Django connects directly to PostgreSQL over TLS so its transactions and stock locks work normally. The Worker schedules the existing Django job to expire reservations and send queued SMS messages.

## 1. Activate the domain and choose billing

Wait for `sasafits.co.ke` to show **Active** in Cloudflare. Cloudflare Containers requires Workers Paid. Check the database and container charges before enabling billing. If you are applying for Cloudflare for Startups, wait for credit approval and confirm coverage in the dashboard before provisioning paid resources. Eligible program accounts can create a credit-covered PlanetScale database from the Hyperdrive dashboard. [Containers pricing](https://developers.cloudflare.com/containers/platform/pricing/) · [Startup Program](https://www.cloudflare.com/startups/) · [PlanetScale credit coverage](https://developers.cloudflare.com/hyperdrive/planetscale/)

## 2. Create the database and deploy

1. Create a **PlanetScale PostgreSQL** database. Copy its **direct, primary** connection URL on port `5432` using a database role that can apply schema migrations. Keep the URL private. The direct connection preserves the PostgreSQL sessions used by the application's advisory locks. [PlanetScale connection modes](https://planetscale.com/blog/scaling-postgres-connections-with-pgbouncer)
2. In Cloudflare **Workers & Pages → Create application → GitHub**, connect `Vicwaso/Sasafits`. Use Worker name `sasa-fits-line`, branch `main`, the repository root, an empty build command, and deploy command `npx --yes wrangler@4.173.0 deploy`. Set the build variable `SKIP_DEPENDENCY_INSTALL` to `1`. The Dockerfile installs and builds the frontend as part of the image. The deployment attaches `shop.sasafits.co.ke`. [Deploy Containers with Workers Builds](https://developers.cloudflare.com/containers/guides/deploy/#deploy-with-workers-builds) · [Workers build variables](https://developers.cloudflare.com/workers/ci-cd/builds/build-image/#skip-dependency-install)
3. Open the Worker’s **Settings → Variables and Secrets**. Add the three values below as **Secrets** and deploy the change. These are runtime settings. [Cloudflare Workers secrets](https://developers.cloudflare.com/workers/configuration/secrets/)

| Secret | Value |
| --- | --- |
| `DATABASE_URL` | PlanetScale’s direct PostgreSQL connection URL |
| `DJANGO_SECRET_KEY` | Generate with `python -c "import secrets; print(secrets.token_hex(48))"` |
| `ADMIN_PATH` | Generate with `python -c "import secrets; print('control-' + secrets.token_hex(12))"` |

4. Open `https://shop.sasafits.co.ke/health/`. Allow time for the first image pull and schema migrations. Refresh until it returns `{"status":"ready"}`. Then open the storefront. It starts with an empty real catalogue and checkout closed.

## 3. Create the Super Admin

Use a local Python environment with the repository’s `requirements.txt` installed. From the repository folder in PowerShell 7, run the following with the same direct PlanetScale database URL. The masked prompt keeps the URL out of the command history. Keep the authenticator enrollment URI private.

```powershell
$env:DATABASE_URL = Read-Host 'Direct PostgreSQL connection URL' -MaskInput
try {
    python manage.py create_staff victor --role super
} finally {
    Remove-Item Env:DATABASE_URL
}
```

Sign in at `https://shop.sasafits.co.ke/staff`. Open the private `ADMIN_PATH` on the same host after signing in to manage staff accounts.

## 4. Test checkout and payments

Add real stock, photos, and Nairobi delivery fees. Add M-Pesa and SMS credentials under the Worker's runtime secrets. Use the provider fields described in [HOSTING.md](HOSTING.md). Keep `PAYMENT_MODE` at `sandbox` during payment acceptance tests. Set `CHECKOUT_ENABLED` to `1` in `wrangler.jsonc` when ready to accept sandbox orders. The scheduled job then runs each minute. If you close checkout after accepting orders, set `RUN_JOBS` to `1` in the Worker’s `vars` so pending messages and reservations are still processed.

For live trading, approve the shop policies, configure live Daraja and SMS credentials, and set `PAYMENT_MODE` to `live`, `POLICIES_APPROVED` to `1`, and `SITE_INDEXABLE` to `1` in the Worker’s `vars`. Verify live callbacks, notifications, and order tracking before inviting customers. Verify the managed backups and test a restore to a separate database branch. [PlanetScale PostgreSQL backups](https://planetscale.com/blog/postgres-backups-under-the-hood)
