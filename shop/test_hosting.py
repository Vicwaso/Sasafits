from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,Mock
from django.test import TestCase,override_settings
from django.core.management import call_command
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from .models import Category,Product,Variant,DeliveryLocation,Notification
from .messaging import send

@override_settings(DEBUG=True,PAYMENT_MODE='test',PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class HostingTests(TestCase):
    def setUp(self):
        self.temp_root=Path(__file__).resolve().parent.parent/"tests-output"
        self.temp_root.mkdir(exist_ok=True)
    def test_storefront_served_from_same_app(self):
        with TemporaryDirectory(dir=self.temp_root) as directory:
            self.assertEqual(Path(directory).resolve().parent,self.temp_root.resolve())
            dist=Path(directory)/'dist';dist.mkdir();(dist/'index.html').write_text('<html>Host storefront</html>')
            with override_settings(BASE_DIR=Path(directory)):
                response=self.client.get('/')
                self.assertEqual(response.status_code,200)
                self.assertIn(b'Host storefront',response.content)
                self.assertEqual(response['Cache-Control'],'no-store')
                staff=self.client.get('/staff')
                self.assertEqual(staff.status_code,200)
                self.assertEqual(staff['X-Robots-Tag'].replace(' ',''),'noindex,nofollow')
                staff.close()
    def test_missing_build_does_not_fake_a_working_store(self):
        with TemporaryDirectory(dir=self.temp_root) as directory,override_settings(BASE_DIR=Path(directory)):
            self.assertEqual(self.client.get('/').status_code,503)
    def test_unknown_api_url_not_replaced_with_html(self):
        self.assertEqual(self.client.get('/api/does-not-exist/').status_code,404)
    def test_readiness_checks_database_and_cache(self):
        self.assertEqual(self.client.get('/health/').json(),{'status':'ready'})
        with patch('config.http.cache.set',side_effect=RuntimeError('Unavailable')):
            self.assertEqual(self.client.get('/health/').status_code,503)
    @override_settings(CHECKOUT_ENABLED=False)
    def test_closed_shop_rejects_orders_before_reservation(self):
        response=APIClient().post('/api/checkout/',{},format='json')
        self.assertEqual(response.status_code,503)
        self.assertFalse(response.data.get('token'))
        self.assertFalse(self.client.get('/api/catalog/').json()['checkout_enabled'])
    def test_fresh_database_catalogue_is_empty_not_sample(self):
        data=self.client.get('/api/catalog/').json()
        self.assertEqual(data['products'],[])
        self.assertEqual(data['locations'],[])
        self.assertFalse(data['demo'])
    @override_settings(SMS_PROVIDER='africastalking',AT_USERNAME='sandbox',AT_API_KEY='unit-test-key',AT_SENDER_ID='')
    @patch('shop.messaging.requests.post')
    def test_sms_requires_provider_acceptance(self,post):
        response=Mock();response.json.return_value={'SMSMessageData':{'Recipients':[{'statusCode':101}]}};post.return_value=response
        n=Notification.objects.create(phone='254712345678',message='Local unit test')
        send(n)
        self.assertEqual(post.call_args.args[0],'https://api.sandbox.africastalking.com/version1/messaging')
        self.assertEqual(post.call_args.kwargs['data']['to'],'+254712345678')
        response.json.return_value={'SMSMessageData':{'Recipients':[]}}
        import requests
        with self.assertRaises(requests.RequestException):send(n)
    @override_settings(SMS_PROVIDER='webhook',SMS_WEBHOOK_URL='',SMS_WEBHOOK_TOKEN='')
    def test_background_worker_can_run_without_messaging_setup(self):
        call_command('run_jobs',once=True)

    def test_delivery_locations_use_same_day_policy(self):
        from shop.serializers import LocationSerializer
        serializer=LocationSerializer(data={'name':'Same-day area','fee':230,'active':True,'eta':'1–2 working days'})
        self.assertTrue(serializer.is_valid(),serializer.errors)
        location=serializer.save()
        self.assertEqual(location.eta,'Same-day delivery')
        self.assertEqual(location.fee,230)

    def test_delivery_policy_migration_preserves_fees(self):
        from django.apps import apps
        from django.db import connection
        from importlib import import_module
        location=DeliveryLocation.objects.create(name='Existing area',fee=275)
        DeliveryLocation.objects.filter(pk=location.pk).update(eta='1–2 working days')
        migrate=import_module('shop.migrations.0002_same_day_delivery').set_same_day_delivery
        from types import SimpleNamespace
        migrate(apps,SimpleNamespace(connection=connection))
        location.refresh_from_db()
        self.assertEqual(location.eta,'Same-day delivery')
        self.assertEqual(location.fee,275)
