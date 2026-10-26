from datetime import timedelta
from django.test import TestCase,override_settings
from django.utils import timezone
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework.exceptions import ValidationError
from .models import *
from .services import *

@override_settings(PAYMENT_MODE='test',DEBUG=True,PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class CommerceTests(TestCase):
    def setUp(self):
        self.cat=Category.objects.create(name='Tops')
        self.product=Product.objects.create(code='T-1',name='Test tee',description='Test',price=1800,cost=900,category=self.cat,status='active')
        self.variant=Variant.objects.create(product=self.product,colour='Black',size='M',stock=2)
        self.location=DeliveryLocation.objects.create(name='Test Nairobi',fee=250)
        self.payload={'name':'Test Buyer','phone':'0712345678','landmark':'Test Building','location_id':self.location.id,'payment_method':'mpesa','items':[{'variant_id':self.variant.id,'quantity':1}]}
        self.staff=User.objects.create_user('dispatcher',password='test',is_staff=True);Profile.objects.create(user=self.staff,role='dispatcher')
        self.rider=User.objects.create_user('rider',password='test',is_staff=True);Profile.objects.create(user=self.rider,role='rider')
    def paid(self,cod=False):
        o=place_order(self.payload|{'payment_method':'cod' if cod else 'mpesa'});p=initiate_payment(o);return confirm_payment(p.pk,'TEST-RECEIPT',p.amount)
    def test_reserves_without_deducting(self):
        place_order(self.payload);self.variant.refresh_from_db();self.assertEqual(self.variant.stock,2);self.assertEqual(available(self.variant),1)
    def test_no_oversell_on_competing_carts(self):
        place_order(self.payload|{'items':[{'variant_id':self.variant.id,'quantity':2}]})
        with self.assertRaises(ValidationError):place_order(self.payload)
    def test_duplicate_cart_lines_cannot_bypass_stock(self):
        with self.assertRaises(ValidationError):place_order(self.payload|{'items':[{'variant_id':self.variant.id,'quantity':2}]*2})
    def test_confirm_deducts_once(self):
        o=place_order(self.payload);p=initiate_payment(o);confirm_payment(p.pk,'ABC',p.amount);confirm_payment(p.pk,'ABC',p.amount)
        self.variant.refresh_from_db();o.refresh_from_db();self.assertEqual(self.variant.stock,1);self.assertEqual(o.amount_paid,2050);self.assertEqual(o.status,'confirmed')
    def test_cod_fee_confirms_but_leaves_items_balance(self):
        o=self.paid(cod=True);self.assertEqual(o.amount_paid,250);self.assertEqual(o.total-o.amount_paid,1800);self.assertTrue(o.stock_deducted)
    def test_fee_snapshot(self):
        o=place_order(self.payload);self.location.fee=999;self.location.save();o.refresh_from_db();self.assertEqual(o.delivery_fee,250)
    def test_prices_not_trusted_from_browser(self):
        o=place_order(self.payload|{'subtotal':1,'delivery_fee':0,'items':[{'variant_id':self.variant.pk,'quantity':1,'price':1}]});self.assertEqual(o.total,2050)
    def test_expired_reservation_releases_stock(self):
        o=place_order(self.payload);o.reservations.update(expires_at=timezone.now()-timedelta(seconds=1));self.assertEqual(available(self.variant),2)
    def test_late_payment_needs_review(self):
        o=place_order(self.payload);p=initiate_payment(o);o.expires_at=timezone.now()-timedelta(seconds=1);o.save();confirm_payment(p.pk,'LATE',p.amount);p.refresh_from_db();self.variant.refresh_from_db();self.assertEqual(p.status,'review');self.assertEqual(self.variant.stock,2)
    def test_wrong_amount_does_not_confirm(self):
        o=place_order(self.payload);p=initiate_payment(o);confirm_payment(p.pk,'WRONG',1);p.refresh_from_db();o.refresh_from_db();self.assertEqual(p.status,'review');self.assertFalse(o.stock_deducted)
    def test_unpaid_cannot_dispatch(self):
        o=place_order(self.payload)
        with self.assertRaises(ValidationError):change_status(o.pk,'dispatched',self.staff)
    def test_cancel_restock_once(self):
        o=self.paid();change_status(o.pk,'cancelled',self.staff);self.variant.refresh_from_db();self.assertEqual(self.variant.stock,2)
        with self.assertRaises(ValidationError):change_status(o.pk,'cancelled',self.staff)
    def test_delivery_records_exact_balance(self):
        o=self.paid(True);o.rider=self.rider;o.save();change_status(o.pk,'dispatched',self.staff);change_status(o.pk,'on_the_way',self.rider)
        with self.assertRaises(ValidationError):change_status(o.pk,'delivered',self.rider,1,'CASH')
        o=change_status(o.pk,'delivered',self.rider,1800,'CASH-001');self.assertEqual(o.amount_paid,2050)
    def test_inactive_location_rejected(self):
        self.location.active=False;self.location.save()
        with self.assertRaises(ValidationError):place_order(self.payload)
    def test_blocked_phone_rejected(self):
        BlockedPhone.objects.create(phone='254712345678',reason='Test')
        with self.assertRaises(ValidationError):place_order(self.payload)
    def test_order_token_required(self):
        o=place_order(self.payload);client=APIClient();self.assertEqual(client.get(f'/api/orders/{o.number}/').status_code,404);self.assertEqual(client.get(f'/api/orders/{o.number}/',HTTP_X_ORDER_TOKEN=o.access_token).status_code,200)
    def test_role_permissions(self):
        client=APIClient();client.force_authenticate(self.rider)
        self.assertEqual(client.post('/api/staff/locations/',{'name':'Forbidden','fee':1}).status_code,403)
        self.assertEqual(client.post(f'/api/staff/stock/{self.variant.pk}/',{'delta':5,'reason':'Forbidden'}).status_code,403)
    def test_rider_sees_only_own_orders(self):
        self.paid();client=APIClient();client.force_authenticate(self.rider);data=client.get('/api/staff/data/').json();self.assertEqual(data['orders'],[]);self.assertNotIn('payments',data);self.assertNotIn('products',data)
    @override_settings(DEBUG=False,PAYMENT_MODE='sandbox')
    def test_test_payment_disabled_in_production(self):
        client=APIClient();self.assertEqual(client.post('/api/orders/NO/test-pay/',{},secure=True).status_code,404)
    def test_unverified_phone_cannot_lookup_orders(self):
        self.paid();self.assertEqual(APIClient().post('/api/orders/lookup/',{'phone':'0712345678'}).status_code,403)
    def test_login_requires_csrf(self):
        c=APIClient(enforce_csrf_checks=True);self.assertEqual(c.post('/api/staff/session/',{'username':'rider','password':'test'}).status_code,403)

    def test_guest_checkout_creates_no_account(self):
        before=User.objects.count()
        client=APIClient()
        self.assertFalse(client.session.get("_auth_user_id"))
        response=client.post("/api/checkout/",self.payload,format="json")
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(User.objects.count(),before)
        self.assertEqual(response.data["order"]["status"],"pending_payment")
