import csv, io, secrets, hashlib, hmac
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import make_password,check_password
from django.db import transaction
from django.db.models import Sum, Q
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied,ValidationError,NotFound
from rest_framework.throttling import ScopedRateThrottle,AnonRateThrottle
from rest_framework.authentication import CSRFCheck
import pyotp
from .models import *
from .serializers import *
from .services import *

class LoginThrottle(AnonRateThrottle): scope='login'
class CheckoutThrottle(AnonRateThrottle): scope='checkout'
def role(request,allowed):
    if not request.user.is_authenticated or not request.user.is_staff: raise PermissionDenied('Staff sign-in required.')
    profile=getattr(request.user,'profile',None)
    current='super' if request.user.is_superuser else (profile.role if profile else '')
    if current!='super' and current not in allowed: raise PermissionDenied('Your role cannot perform this action.')
    return current
def owned_order(request,number):
    o=Order.objects.filter(number=number).first()
    if not o or not secrets.compare_digest(o.access_token,request.headers.get('X-Order-Token','')): raise NotFound('Order not found. Use the link saved after checkout or look it up securely.')
    return o

@api_view(['GET'])
@permission_classes([AllowAny])
def catalog(request):
    products=Product.objects.filter(status='active',variants__stock__gt=0).distinct().prefetch_related('variants').select_related('category').order_by('-created_at')
    return Response({'products':ProductSerializer(products,many=True).data,'locations':LocationSerializer(DeliveryLocation.objects.filter(active=True),many=True).data,'whatsapp':settings.SHOP_WHATSAPP,'email':settings.SHOP_EMAIL,'payment_mode':settings.PAYMENT_MODE,'csrf':get_token(request),'demo':False,'checkout_enabled':settings.CHECKOUT_ENABLED,'categories':list(Category.objects.order_by('name').values_list('name',flat=True)),'site_url':settings.SITE_URL,'site_indexable':settings.SITE_INDEXABLE,'instagram':settings.SHOP_INSTAGRAM,'tiktok':settings.SHOP_TIKTOK})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([CheckoutThrottle])
def checkout(request):
    if not settings.CHECKOUT_ENABLED:return Response({'detail':'The shop is not accepting orders yet.'},status=503)
    data=dict(request.data)
    data['_verified_phone']=request.session.get('verified_phone')==phone(data.get('phone',''))
    order=place_order(data)
    return Response({'order':OrderSerializer(order).data,'token':order.access_token},status=201)

@api_view(['GET'])
@permission_classes([AllowAny])
def order_detail(request,number):
    o=owned_order(request,number)
    if not o.stock_deducted and o.expires_at<timezone.now() and o.status in ['pending_payment','awaiting_delivery_fee']:
        o.status='expired';o.save();o.reservations.update(active=False)
    return Response(OrderSerializer(o).data)

@api_view(['POST'])
@permission_classes([AllowAny])
def pay(request,number):
    o=owned_order(request,number); p=initiate_payment(o)
    return Response({'reference':p.reference,'status':p.status,'test_mode':settings.PAYMENT_MODE=='test','message':'Test mode: no money moves.' if settings.PAYMENT_MODE=='test' else 'Check your phone to enter your M-Pesa PIN.'})

@api_view(['POST'])
@permission_classes([AllowAny])
def test_pay(request,number):
    if not settings.DEBUG or settings.PAYMENT_MODE!='test': raise NotFound()
    o=owned_order(request,number)
    p=o.payments.filter(status='pending').first()
    if not p: raise ValidationError('Start a test payment first.')
    o=confirm_payment(p.pk,'TEST'+secrets.token_hex(6).upper(),p.amount)
    return Response(OrderSerializer(o).data)

@api_view(['POST'])
@permission_classes([AllowAny])
def callback(request,secret):
    p=Payment.objects.filter(callback_secret=secret).first()
    if not p: raise NotFound()
    cb=request.data.get('Body',{}).get('stkCallback',{})
    if cb.get('CheckoutRequestID')!=p.checkout_id: raise ValidationError('Unknown checkout request.')
    if p.status in ['paid','review']: return Response({'ResultCode':0,'ResultDesc':'Already recorded'})
    if cb.get('ResultCode')!=0:
        p.status='failed';p.description=str(cb.get('ResultDesc','Payment failed'))[:500];p.save()
        return Response({'ResultCode':0,'ResultDesc':'Recorded'})
    values={x.get('Name'):x.get('Value') for x in cb.get('CallbackMetadata',{}).get('Item',[])}
    if not values.get('MpesaReceiptNumber') or str(values.get('PhoneNumber'))!=p.order.mpesa_phone: raise ValidationError('Payment metadata mismatch.')
    stamp,password=mpesa_password()
    # Verify success with Daraja; the callback URL alone never marks an order paid.
    status=daraja('/mpesa/stkpushquery/v1/query',{'BusinessShortCode':settings.MPESA_SHORTCODE,'Password':password,'Timestamp':stamp,'CheckoutRequestID':p.checkout_id})
    if str(status.get('ResultCode'))!='0': raise ValidationError('Provider confirmation is pending.')
    confirm_payment(p.pk,str(values['MpesaReceiptNumber']),int(values.get('Amount',0)))
    return Response({'ResultCode':0,'ResultDesc':'Accepted'})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def request_otp(request):
    mobile=phone(request.data.get('phone',''))
    if PhoneCode.objects.filter(phone=mobile,created_at__gt=timezone.now()-timedelta(seconds=60)).exists():
        raise ValidationError('Wait a minute before requesting another code.')
    code=str(secrets.randbelow(900000)+100000)
    PhoneCode.objects.create(phone=mobile,digest=make_password(code),expires_at=timezone.now()+timedelta(minutes=5))
    Notification.objects.create(phone=mobile,message=f'Your SASA FITS LINE code is {code}. Expires in 5 minutes. Never share it.')
    return Response({'message':'Code queued for delivery.','test_code':code if settings.DEBUG and settings.PAYMENT_MODE=='test' else None})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def verify_otp(request):
    mobile=phone(request.data.get('phone',''))
    with transaction.atomic():
        otp=PhoneCode.objects.select_for_update().filter(phone=mobile,used=False,expires_at__gt=timezone.now()).order_by('-id').first()
        if not otp or otp.attempts>=5: raise ValidationError('Code expired. Request another one.')
        otp.attempts+=1; valid=check_password(str(request.data.get('code','')),otp.digest)
        otp.used=valid;otp.save()
    if not valid: raise ValidationError('That code is not correct.')
    request.session.cycle_key();request.session['verified_phone']=mobile
    return Response({'verified':True})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def lookup(request):
    mobile=phone(request.data.get('phone',''))
    if request.session.get('verified_phone')!=mobile: raise PermissionDenied('Verify your phone with an SMS code first.')
    orders=Order.objects.filter(phone=mobile).order_by('-created_at')
    if request.data.get('number'): orders=orders.filter(number=str(request.data['number']).upper())
    return Response([{'order':OrderSerializer(o).data,'token':o.access_token} for o in orders[:30]])

@api_view(['POST'])
@permission_classes([AllowAny])
def stock_alert(request):
    v=Variant.objects.filter(id=request.data.get('variant_id')).first()
    if not v: raise NotFound()
    StockAlert.objects.get_or_create(variant=v,phone=phone(request.data.get('phone','')),notified=False)
    return Response({'message':'You are on the list. We will text when this fit is back.'})

@csrf_protect
@api_view(['GET','POST','DELETE'])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def staff_session(request):
    if request.method=='GET':
        if not request.user.is_authenticated: return Response({'authenticated':False,'csrf':get_token(request)})
        r=role(request,['sales','inventory','dispatcher','rider','accountant'])
        return Response({'authenticated':True,'username':request.user.username,'role':r,'csrf':get_token(request)})
    check=CSRFCheck(lambda r:None)
    check.process_request(request)
    reason=check.process_view(request,lambda r:None,(),{})
    if reason:raise PermissionDenied('CSRF verification failed. Reload the sign-in page.')
    if request.method=='DELETE': logout(request);return Response({'ok':True})
    user=authenticate(request,username=request.data.get('username'),password=request.data.get('password'))
    if not user or not user.is_staff: raise PermissionDenied('Sign-in details are not correct.')
    profile=getattr(user,'profile',None)
    if user.is_superuser or (profile and profile.role=='super'):
        if not profile or not profile.totp_secret:
            if not settings.DEBUG: raise PermissionDenied('Set up super admin 2FA before signing in.')
        elif not pyotp.TOTP(profile.totp_secret).verify(str(request.data.get('otp','')),valid_window=1): raise PermissionDenied('Enter your current authenticator code.')
    login(request,user);request.session.set_expiry(1800);request.session['staff_mfa']=bool(profile and profile.totp_secret)
    return Response({'authenticated':True,'role':'super' if user.is_superuser else profile.role,'username':user.username,'csrf':get_token(request)})

@api_view(['GET'])
def staff_data(request):
    r=role(request,['sales','inventory','dispatcher','rider','accountant'])
    orders=Order.objects.all().order_by('-created_at')
    if r=='rider': orders=orders.filter(rider=request.user).exclude(status__in=['pending_payment','awaiting_delivery_fee','cancelled','expired'])
    data={'orders':OrderSerializer(orders[:300],many=True).data if r!='inventory' else [],'role':r}
    if r in ['super','inventory']:
        data['products']=ProductSerializer(Product.objects.all().prefetch_related('variants'),many=True).data
    if r in ['super','accountant','sales']:
        data['payments']=list(Payment.objects.values('id','order__number','reference','receipt','amount','status','description','created_at')[:500])
    if r in ['super','dispatcher']:
        data['riders']=list(User.objects.filter(profile__role='rider',is_active=True).values('id','username','first_name'))
    if r=='super':
        data['locations']=LocationSerializer(DeliveryLocation.objects.all(),many=True).data
        data['activity']=list(Activity.objects.values('actor__username','action','detail','created_at').order_by('-id')[:100])
        data['staff']=list(Profile.objects.values('user__username','role','user__is_active'))
        data['refunds']=list(Refund.objects.values('id','order__number','amount','reason','status','reference'))
    if r in ['super','accountant']:
        paid=Payment.objects.filter(status='paid').aggregate(n=Sum('amount'))['n'] or 0
        sold=OrderItem.objects.filter(order__status='delivered')
        revenue=sum(x.price*x.quantity for x in sold)
        cost=sum(x.cost*x.quantity for x in sold)
        expenses=Expense.objects.aggregate(n=Sum('amount'))['n'] or 0
        refunded=Refund.objects.filter(status='completed').aggregate(n=Sum('amount'))['n'] or 0
        data['report']={'collected':paid,'delivered_item_revenue':revenue,'item_cost':cost,'expenses':expenses,'refunded':refunded,'gross_item_profit':revenue-cost,'net_item_profit':revenue-cost-expenses-refunded}
    return Response(data)

@api_view(['POST'])
def staff_order(request,pk):
    r=role(request,['sales','dispatcher','rider'])
    o=Order.objects.filter(pk=pk).first()
    if not o: raise NotFound()
    if r=='rider' and o.rider_id!=request.user.id: raise PermissionDenied()
    if 'rider_id' in request.data:
        if r not in ['super','dispatcher']: raise PermissionDenied()
        rider=User.objects.filter(pk=request.data['rider_id'],profile__role='rider',is_active=True).first()
        if not rider: raise ValidationError('Choose an active rider.')
        o.rider=rider;o.save();Activity.objects.create(actor=request.user,action='Assigned rider',detail={'order':o.number,'rider':rider.username})
    if 'status' in request.data:
        status=request.data['status']
        if r=='rider' and status not in ['on_the_way','delivered','failed']: raise PermissionDenied()
        if r=='sales' and status not in ['cancelled']: raise PermissionDenied()
        o=change_status(o.pk,status,request.user,request.data.get('received',0),request.data.get('receipt',''))
    return Response(OrderSerializer(o).data)

@api_view(['POST'])
def staff_stock(request,pk):
    role(request,['inventory'])
    try: delta=int(request.data.get('delta',0))
    except (ValueError,TypeError): raise ValidationError('Enter a whole number.')
    reason=str(request.data.get('reason','')).strip()
    if not reason or not delta: raise ValidationError('Enter an adjustment and reason.')
    with transaction.atomic():
        v=Variant.objects.select_for_update().get(pk=pk)
        if v.stock+delta<0 or (delta<0 and available(v)+delta<0): raise ValidationError('Stock is reserved or adjustment is below zero.')
        v.stock+=delta;v.save()
        StockMovement.objects.create(variant=v,delta=delta,reason=reason,actor=request.user)
        Activity.objects.create(actor=request.user,action='Stock adjustment',detail={'variant':pk,'delta':delta,'reason':reason})
        if delta>0:
            for alert in StockAlert.objects.filter(variant=v,notified=False):
                Notification.objects.create(phone=alert.phone,message=f'{v.product.name} / {v.colour} / {v.size} is back at SASA FITS LINE.')
                alert.notified=True;alert.save()
    return Response(VariantSerializer(v).data)

@api_view(['POST','PUT'])
def staff_product(request,pk=None):
    role(request,['inventory'])
    d=request.data
    for field in ['name','code','category','description','price']:
        if field not in d: raise ValidationError({field:'Required'})
    try: price=int(d['price']);cost=int(d.get('cost',0)); sale=int(d['sale_price']) if d.get('sale_price') else None
    except (ValueError,TypeError): raise ValidationError('Enter whole KES amounts.')
    if price<=0 or cost<0 or (sale is not None and not 0<sale<=price): raise ValidationError('Check product prices.')
    images=d.get('images',[])
    if not isinstance(images,list) or any(not str(x).startswith(('https://','/assets/')) for x in images): raise ValidationError('Use HTTPS image URLs or local asset paths.')
    with transaction.atomic():
        cat,_=Category.objects.get_or_create(name=d['category'])
        p=Product.objects.get(pk=pk) if pk else Product()
        for f in ['name','code','description']: setattr(p,f,str(d[f]))
        if d.get('status','draft') not in ['draft','active','hidden']: raise ValidationError('Invalid product status.')
        p.category=cat;p.price=price;p.cost=cost;p.sale_price=sale;p.images=images;p.tags=d.get('tags',[]);p.status=d.get('status','draft');p.save()
        # Existing variant counts can only change through audited stock adjustments.
        for v in d.get('variants',[]):
            variant,created=Variant.objects.get_or_create(product=p,colour=v['colour'],size=v.get('size','One size'),defaults={'stock':max(0,int(v.get('stock',0)))})
            if created and variant.stock: StockMovement.objects.create(variant=variant,delta=variant.stock,reason='Opening stock',actor=request.user)
        Activity.objects.create(actor=request.user,action='Product saved',detail={'product':p.code})
    return Response(ProductSerializer(p).data)

@api_view(['POST'])
def staff_location(request):
    role(request,[])
    obj=DeliveryLocation.objects.filter(pk=request.data.get('id')).first()
    serializer=LocationSerializer(obj,data=request.data);serializer.is_valid(raise_exception=True);serializer.save()
    Activity.objects.create(actor=request.user,action='Delivery fee changed',detail=serializer.data)
    return Response(serializer.data)

@api_view(['POST'])
def manual_match(request):
    role(request,['sales'])
    # Manual matching never trusts customer-supplied codes: staff must verify merchant statement.
    if request.data.get('verified_statement') is not True: raise ValidationError('Verify the receipt against the merchant statement first.')
    p=Payment.objects.filter(pk=request.data.get('payment_id')).first()
    if not p: raise NotFound()
    receipt=str(request.data.get('receipt','')).strip().upper()
    if not receipt or len(receipt)>50: raise ValidationError('Enter a valid receipt.')
    o=confirm_payment(p.pk,receipt,int(request.data.get('amount',0)))
    Activity.objects.create(actor=request.user,action='Manual payment match',detail={'order':o.number,'receipt':receipt})
    return Response(OrderSerializer(o).data)

@api_view(['GET'])
def export_csv(request):
    role(request,['accountant'])
    output=io.StringIO();writer=csv.writer(output);writer.writerow(['Order','Date','Status','Items KES','Delivery KES','Discount KES','Paid KES','Balance KES'])
    for o in Order.objects.all():writer.writerow([o.number,o.created_at.isoformat(),o.status,o.subtotal,o.delivery_fee,o.discount,o.amount_paid,max(0,o.total-o.amount_paid)])
    response=HttpResponse(output.getvalue(),content_type='text/csv');response['Content-Disposition']='attachment; filename="sasa-orders.csv"';return response

@api_view(['POST'])
def refund(request):
    role(request,[])
    o=Order.objects.get(pk=request.data['order_id'])
    amount=int(request.data.get('amount',0));reason=str(request.data.get('reason','')).strip()
    if not 0<amount<=o.amount_paid or not reason:raise ValidationError('Enter a reason and an amount within the received payment.')
    r=Refund.objects.create(order=o,amount=amount,reason=reason)
    Activity.objects.create(actor=request.user,action='Refund requested',detail={'order':o.number,'amount':amount})
    return Response({'id':r.id,'status':r.status,'message':'Refund recorded for approval; no funds have been sent.'})

@api_view(['GET'])
@permission_classes([AllowAny])
def product_detail(request,pk):
    product=Product.objects.filter(pk=pk,status='active').select_related('category').prefetch_related('variants').first()
    if not product:raise NotFound('This piece is not available.')
    return Response(ProductSerializer(product).data)
