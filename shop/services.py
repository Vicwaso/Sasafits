import base64, secrets, re
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError
import requests
from .models import *

def phone(value):
    value=re.sub(r'\D','',str(value))
    if value.startswith('0'): value='254'+value[1:]
    if not re.fullmatch(r'254[17]\d{8}',value): raise ValidationError({'phone':'Enter a Kenyan mobile number, e.g. 0712 345 678.'})
    return value

def available(v):
    reserved=Reservation.objects.filter(variant=v,active=True,expires_at__gt=timezone.now()).aggregate(n=Sum('quantity'))['n'] or 0
    return max(0,v.stock-reserved)

def notify(order,message):
    Notification.objects.create(phone=order.phone,message=f'SASA FITS LINE · {order.number}: {message}')

@transaction.atomic
def place_order(data):
    customer_phone=phone(data.get('phone',''))
    if BlockedPhone.objects.filter(phone=customer_phone).exists(): raise ValidationError('Please contact the shop before placing an order.')
    if not settings.DEBUG and not data.get('_verified_phone'): raise ValidationError('Verify your phone number before ordering.')
    location=DeliveryLocation.objects.filter(id=data.get('location_id'),active=True).first()
    if not location: raise ValidationError({'location':'Choose an available Nairobi delivery area.'})
    for field in ['name','landmark']:
        if not str(data.get(field,'')).strip(): raise ValidationError({field:'This field is required.'})
        if len(str(data[field]))>300: raise ValidationError({field:'Please use fewer than 300 characters.'})
    method=data.get('payment_method','mpesa')
    if method not in ['mpesa','cod']: raise ValidationError('Choose M-Pesa or pay on delivery.')
    quantities={}
    for item in data.get('items',[]):
        try: vid=int(item['variant_id']); qty=int(item['quantity'])
        except (KeyError,ValueError,TypeError): raise ValidationError('Invalid cart item.')
        if not 1<=qty<=20: raise ValidationError('Choose between 1 and 20 pieces.')
        quantities[vid]=quantities.get(vid,0)+qty
    if not quantities or len(quantities)>30: raise ValidationError('Your cart needs between 1 and 30 different items.')
    variants=list(Variant.objects.select_for_update().select_related('product').filter(id__in=sorted(quantities)).order_by('id'))
    if len(variants)!=len(quantities): raise ValidationError('An item is no longer available.')
    subtotal=0
    for v in variants:
        if v.product.status!='active' or available(v)<quantities[v.id]: raise ValidationError(f'{v.product.name} / {v.colour} / {v.size} has insufficient stock.')
        subtotal+=(v.product.sale_price or v.product.price)*quantities[v.id]
    promo=Promotion.objects.filter(code=str(data.get('promo','')).upper(),active=True).first()
    discount=0
    if data.get('promo'):
        if not promo or (promo.expires_at and promo.expires_at<timezone.now()) or not 0<promo.percent<=100: raise ValidationError('That discount code is not available.')
        discount=subtotal*promo.percent//100
    order=Order.objects.create(name=data['name'].strip(),phone=customer_phone,mpesa_phone=phone(data.get('mpesa_phone') or customer_phone),email=data.get('email',''),location=location.name,landmark=data['landmark'].strip(),recipient_name=data.get('recipient_name',''),recipient_phone=phone(data['recipient_phone']) if data.get('recipient_phone') else '',notes=str(data.get('notes',''))[:1000],delivery_fee=location.fee,subtotal=subtotal,discount=discount,payment_method=method,status='awaiting_delivery_fee' if method=='cod' else 'pending_payment',expires_at=timezone.now()+timedelta(minutes=15))
    for v in variants:
        qty=quantities[v.id]
        OrderItem.objects.create(order=order,variant=v,name=v.product.name,colour=v.colour,size=v.size,quantity=qty,price=v.product.sale_price or v.product.price,cost=v.product.cost)
        Reservation.objects.create(order=order,variant=v,quantity=qty,expires_at=order.expires_at)
    return order

def daraja(path,payload=None):
    if not all([settings.MPESA_CONSUMER_KEY,settings.MPESA_CONSUMER_SECRET,settings.MPESA_SHORTCODE,settings.MPESA_PASSKEY,settings.MPESA_CALLBACK_BASE]): raise ValidationError('M-Pesa is not configured. Please contact the shop.')
    host='https://api.safaricom.co.ke' if settings.PAYMENT_MODE=='live' else 'https://sandbox.safaricom.co.ke'
    try:
        result=requests.get(host+'/oauth/v1/generate?grant_type=client_credentials',auth=(settings.MPESA_CONSUMER_KEY,settings.MPESA_CONSUMER_SECRET),timeout=15)
        result.raise_for_status()
        response=requests.post(host+path,json=payload,headers={'Authorization':'Bearer '+result.json()['access_token']},timeout=20)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException,ValueError,KeyError): raise ValidationError('M-Pesa is taking longer than expected. Check payment status before retrying.')

def mpesa_password():
    stamp=timezone.localtime().strftime('%Y%m%d%H%M%S')
    password=base64.b64encode((settings.MPESA_SHORTCODE+settings.MPESA_PASSKEY+stamp).encode()).decode()
    return stamp,password

@transaction.atomic
def initiate_payment(order):
    order=Order.objects.select_for_update().get(pk=order.pk)
    if order.stock_deducted: raise ValidationError('This order is already confirmed.')
    if order.expires_at<=timezone.now() or order.status in ['cancelled','expired']: raise ValidationError('This reservation expired. Please return to your cart.')
    existing=order.payments.filter(status='pending').first()
    if existing: return existing
    p=Payment.objects.create(order=order,reference='PAY-'+secrets.token_hex(12),amount=order.due_now)
    if settings.PAYMENT_MODE=='test':
        p.checkout_id='TEST-'+secrets.token_hex(10)
        p.save(); return p
    stamp,password=mpesa_password()
    try:
        result=daraja('/mpesa/stkpush/v1/processrequest',{'BusinessShortCode':settings.MPESA_SHORTCODE,'Password':password,'Timestamp':stamp,'TransactionType':'CustomerPayBillOnline','Amount':p.amount,'PartyA':order.mpesa_phone,'PartyB':settings.MPESA_SHORTCODE,'PhoneNumber':order.mpesa_phone,'CallBackURL':settings.MPESA_CALLBACK_BASE.rstrip('/')+'/api/payments/callback/'+p.callback_secret+'/','AccountReference':order.number,'TransactionDesc':'SASA FITS LINE order'})
        if str(result.get('ResponseCode'))!='0': raise ValidationError('The payment prompt could not be sent.')
        p.checkout_id=result['CheckoutRequestID']; p.save()
    except ValidationError:
        p.status='failed';p.save()
        # Commit failure state so retry is possible.
        return p
    return p

@transaction.atomic
def confirm_payment(payment_id,receipt,amount):
    # Always acquire order before payment, consistent with checkout/status actions.
    pre=Payment.objects.get(pk=payment_id)
    order=Order.objects.select_for_update().get(pk=pre.order_id)
    p=Payment.objects.select_for_update().get(pk=payment_id)
    if p.status=='paid': return order
    if Payment.objects.exclude(pk=p.pk).filter(receipt=receipt).exists(): raise ValidationError('Receipt already matched to a different payment.')
    p.receipt=receipt
    if amount!=p.amount or order.expires_at<=timezone.now() or order.status in ['cancelled','expired'] or order.stock_deducted:
        p.status='review'; p.description='Amount mismatch, late or duplicate payment. Staff reconciliation required.';p.save()
        return order
    variants={v.id:v for v in Variant.objects.select_for_update().filter(id__in=order.items.values_list('variant_id',flat=True)).order_by('id')}
    for item in order.items.all():
        v=variants[item.variant_id]
        if v.stock<item.quantity: p.status='review';p.description='Stock unavailable; refund review required.';p.save();return order
    for item in order.items.all():
        v=variants[item.variant_id];v.stock-=item.quantity;v.save(update_fields=['stock'])
        StockMovement.objects.create(variant=v,delta=-item.quantity,reason='Paid order '+order.number)
    order.reservations.update(active=False)
    order.stock_deducted=True;order.amount_paid+=amount;order.status='confirmed';order.save()
    p.status='paid';p.save()
    notify(order,'Payment received. Your order is confirmed. Same-day delivery within Nairobi. Delivery fee is non-refundable, including refused delivery, unreachable recipient or cancellation after dispatch.')
    return order

@transaction.atomic
def change_status(order_id,status,actor,received=0,receipt=''):
    order=Order.objects.select_for_update().get(pk=order_id)
    transitions={'pending_payment':['cancelled'],'awaiting_delivery_fee':['cancelled'],'confirmed':['dispatched','cancelled'],'dispatched':['on_the_way','failed'],'on_the_way':['delivered','failed'],'failed':['dispatched','returned'],'delivered':['returned']}
    if status not in transitions.get(order.status,[]): raise ValidationError('That status change is not allowed.')
    if status in ['dispatched','on_the_way','delivered'] and not order.stock_deducted: raise ValidationError('Payment must be confirmed before dispatch.')
    if status=='dispatched' and not order.rider_id: raise ValidationError('Assign a rider first.')
    if status=='delivered' and order.total>order.amount_paid:
        due=order.total-order.amount_paid
        if int(received)!=due or not receipt.strip(): raise ValidationError(f'Record exactly KES {due} and a cash or M-Pesa reference.')
        Payment.objects.create(order=order,reference='DOOR-'+secrets.token_hex(12),receipt=receipt,amount=due,status='paid',description='Collected at door by '+actor.username)
        order.amount_paid+=due
    if status in ['cancelled','returned']:
        order.reservations.update(active=False)
        if order.stock_deducted:
            for item in order.items.select_related('variant').order_by('variant_id'):
                v=Variant.objects.select_for_update().get(pk=item.variant_id);v.stock+=item.quantity;v.save()
                StockMovement.objects.create(variant=v,delta=item.quantity,reason=status+' '+order.number,actor=actor)
            order.stock_deducted=False
    order.status=status;order.save()
    Activity.objects.create(actor=actor,action='Order status changed',detail={'order':order.number,'status':status})
    notify(order,'Your order is '+status.replace('_',' ')+'.')
    return order
