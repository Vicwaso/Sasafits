from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.core.cache import cache
from django.db.migrations.executor import MigrationExecutor
from django.contrib.auth.models import User
from shop.models import Product,DeliveryLocation
from shop.messaging import configured

class Command(BaseCommand):
    help='Verify deployment wiring. Use --launch to include business activation requirements.'
    def add_arguments(self,p):p.add_argument('--launch',action='store_true')
    def handle(self,*args,**options):
        failures=[]
        def check(label,condition):
            self.stdout.write(('OK   ' if condition else 'FAIL ')+label)
            if not condition:failures.append(label)
        check('Debug disabled',not settings.DEBUG)
        check('PostgreSQL configured',connection.vendor=='postgresql')
        check('Shared cache configured',bool(settings.REDIS_URL or settings.CLOUDFLARE_CONTAINER))
        check('Storefront build exists',(settings.BASE_DIR/'dist'/'index.html').is_file())
        check('HTTPS redirect enabled',settings.SECURE_SSL_REDIRECT)
        check('No wildcard host','*' not in settings.ALLOWED_HOSTS)
        try:
            check('Database migrations applied',not MigrationExecutor(connection).migration_plan(MigrationExecutor(connection).loader.graph.leaf_nodes()))
            cache.set('host-check','ok',10)
            check('Shared cache responds',cache.get('host-check')=='ok')
        except Exception:
            check('Database and cache reachable',False)
        if options['launch']:
            check('Checkout explicitly enabled',settings.CHECKOUT_ENABLED)
            check('Public SEO enabled on HTTPS domain',settings.SITE_INDEXABLE and settings.SITE_URL.startswith('https://') and 'example.com' not in settings.SITE_URL)
            check('Approved policies recorded',settings.POLICIES_APPROVED)
            check('Live payment mode selected',settings.PAYMENT_MODE=='live')
            check('Daraja credentials configured',all([settings.MPESA_CONSUMER_KEY,settings.MPESA_CONSUMER_SECRET,settings.MPESA_SHORTCODE,settings.MPESA_PASSKEY]))
            check('HTTPS callback configured',settings.MPESA_CALLBACK_BASE.startswith('https://'))
            check('SMS provider configured',configured())
            check('Shop contact configured',bool(settings.SHOP_WHATSAPP and settings.SHOP_EMAIL))
            try:
                check('Super admin has authenticator',User.objects.filter(is_superuser=True,is_active=True,profile__totp_secret__gt='').exists())
                check('Active delivery areas exist',DeliveryLocation.objects.filter(active=True).exists())
                check('Saleable products exist',Product.objects.filter(status='active',variants__stock__gt=0).exists())
            except Exception:check('Business data available',False)
        if failures:raise CommandError(f'{len(failures)} deployment check(s) need attention. No secrets were printed.')
        self.stdout.write('Host checks passed. Provider end-to-end tests still need the real host and credentials.')
