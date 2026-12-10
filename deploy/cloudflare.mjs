import { DurableObject } from 'cloudflare:workers';

const HTTP_PORT = 8000;
const runtimeKeys = [
  'DJANGO_SECRET_KEY', 'ADMIN_PATH', 'CHECKOUT_ENABLED', 'POLICIES_APPROVED',
  'PAYMENT_MODE', 'MPESA_CONSUMER_KEY', 'MPESA_CONSUMER_SECRET', 'MPESA_SHORTCODE',
  'MPESA_PASSKEY', 'SMS_PROVIDER', 'AT_USERNAME', 'AT_API_KEY', 'AT_SENDER_ID',
  'SMS_WEBHOOK_URL', 'SMS_WEBHOOK_TOKEN', 'SHOP_WHATSAPP', 'SHOP_EMAIL',
  'SHOP_INSTAGRAM', 'SHOP_TIKTOK', 'SITE_INDEXABLE',
];

export class Shop extends DurableObject {
  starting;
  prepared = false;
  job;

  runtimeEnvironment() {
    const { SHOP_HOST, DATABASE_URL, DJANGO_SECRET_KEY, ADMIN_PATH } = this.env;
    if (!DATABASE_URL || !DJANGO_SECRET_KEY || !ADMIN_PATH) {
      throw new Error('DATABASE_URL, DJANGO_SECRET_KEY and ADMIN_PATH are required');
    }
    if (!/^[a-z0-9-]{16,80}$/.test(ADMIN_PATH)) {
      throw new Error('Set ADMIN_PATH to a private random path');
    }
    const database = new URL(DATABASE_URL);
    if (!['postgres:', 'postgresql:'].includes(database.protocol) || database.port === '6432') {
      throw new Error('Use a direct PostgreSQL URL with session support');
    }
    database.searchParams.set('sslmode', 'verify-full');
    database.searchParams.set('sslrootcert', '/etc/ssl/certs/ca-certificates.crt');
    database.searchParams.set('connect_timeout', '10');
    const origin = 'https://' + SHOP_HOST;
    return {
      ...Object.fromEntries(runtimeKeys.filter(key => typeof this.env[key] === 'string')
        .map(key => [key, this.env[key]])),
      DATABASE_URL: database.toString(),
      DEBUG: '0',
      CLOUDFLARE_CONTAINER: '1',
      ALLOWED_HOSTS: SHOP_HOST,
      CORS_ALLOWED_ORIGINS: origin,
      SITE_URL: origin,
      MPESA_CALLBACK_BASE: origin,
    };
  }

  async startContainer() {
    const container = this.ctx.container;
    if (!container.running) {
      container.start({
        image: container.images.base,
        instance: 'basic',
        enableInternet: true,
        entrypoint: ['/bin/sh', '/app/deploy/cloudflare-start.sh'],
        env: this.runtimeEnvironment(),
      });
      await container.setInactivityTimeout(30_000);
    }

    const port = container.getTcpPort(HTTP_PORT);
    const deadline = Date.now() + 25_000;
    while (Date.now() < deadline) {
      try {
        const response = await port.fetch('http://container/health/', {
          headers: {
            'x-forwarded-host': this.env.SHOP_HOST,
            'x-forwarded-proto': 'https',
          },
          signal: AbortSignal.timeout(1_500),
        });
        await response.body?.cancel();
        if (response.ok) {
          this.prepared = true;
          return;
        }
      } catch {
        // Gunicorn may still be starting.
      }
      await scheduler.wait(250);
    }
    throw new Error('Django did not become ready');
  }

  async ready() {
    if (this.prepared && this.ctx.container.running) return;
    this.prepared = false;
    this.starting ??= this.startContainer().finally(() => { this.starting = undefined; });
    await this.starting;
  }

  async fetch(request) {
    await this.ready();
    const original = new URL(request.url);
    const internal = new URL('http://container');
    internal.pathname = original.pathname;
    internal.search = original.search;
    const forwarded = new Request(new Request(internal, request), { redirect: 'manual' });
    forwarded.headers.delete('host');
    forwarded.headers.set('x-forwarded-host', original.host);
    forwarded.headers.set('x-forwarded-proto', original.protocol.slice(0, -1));
    forwarded.headers.set('x-forwarded-for', request.headers.get('cf-connecting-ip') ?? '');
    return this.ctx.container.getTcpPort(HTTP_PORT).fetch(forwarded);
  }

  async runJobsOnce() {
    await this.ready();
    const process = await this.ctx.container.exec(
      ['python', 'manage.py', 'run_jobs', '--once'],
      { cwd: '/app', env: this.runtimeEnvironment(), signal: AbortSignal.timeout(50_000) },
    );
    const result = await process.output();
    if (result.exitCode !== 0) throw new Error('Scheduled Django job failed');
  }

  runJobs() {
    this.job ??= this.runJobsOnce().finally(() => { this.job = undefined; });
    return this.job;
  }
}

export default {
  async fetch(request, env) {
    if (new URL(request.url).hostname !== env.SHOP_HOST) {
      return new Response('Not found', { status: 404 });
    }
    try {
      return await env.SHOP.getByName(env.WORKER_VERSION.id).fetch(request);
    } catch (error) {
      console.error('Shop container request failed', error.name);
      return new Response('The shop is temporarily unavailable. Please try again shortly.', {
        status: 503,
        headers: { 'Cache-Control': 'no-store', 'Retry-After': '15' },
      });
    }
  },

  async scheduled(_controller, env) {
    if (env.RUN_JOBS === '1' || env.CHECKOUT_ENABLED === '1') {
      await env.SHOP.getByName(env.WORKER_VERSION.id).runJobs();
    }
  },
};
