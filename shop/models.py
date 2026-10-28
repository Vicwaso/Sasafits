import secrets
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
def token(): return secrets.token_urlsafe(32)
def order_number(): return 'SFL-'+secrets.token_hex(4).upper()
class Profile(models.Model):
    user=models.OneToOneField(User,on_delete=models.CASCADE,related_name='profile')
    role=models.CharField(max_length=20,choices=[(x,x) for x in ['super','sales','inventory','dispatcher','rider','accountant']])
    totp_secret=models.CharField(max_length=64,blank=True)
class Category(models.Model):
    name=models.CharField(max_length=80,unique=True)
    def __str__(self): return self.name
class Product(models.Model):
    code=models.CharField(max_length=20,unique=True)
    name=models.CharField(max_length=160)
    description=models.TextField()
    category=models.ForeignKey(Category,on_delete=models.PROTECT)
    price=models.PositiveIntegerField()
    sale_price=models.PositiveIntegerField(null=True,blank=True)
    cost=models.PositiveIntegerField(default=0)
    status=models.CharField(max_length=10,choices=[(x,x) for x in ['draft','active','hidden']],default='draft')
    images=models.JSONField(default=list)
    tags=models.JSONField(default=list)
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name
class Variant(models.Model):
    product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name='variants')
    colour=models.CharField(max_length=40)
    size=models.CharField(max_length=20,default='One size')
    stock=models.PositiveIntegerField(default=0)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['product','colour','size'],name='unique_variant')]
    def __str__(self): return f'{self.product} / {self.colour} / {self.size}'
class DeliveryLocation(models.Model):
    name=models.CharField(max_length=100,unique=True)
    fee=models.PositiveIntegerField()
    active=models.BooleanField(default=True)
    eta=models.CharField(max_length=80,default='Same-day delivery',choices=[('Same-day delivery','Same-day delivery')])
    def __str__(self): return self.name
class BlockedPhone(models.Model):
    phone=models.CharField(max_length=12,unique=True)
    reason=models.TextField()
class Order(models.Model):
    number=models.CharField(max_length=20,default=order_number,unique=True)
    access_token=models.CharField(max_length=64,default=token,unique=True)
    name=models.CharField(max_length=120)
    phone=models.CharField(max_length=12)
    mpesa_phone=models.CharField(max_length=12)
    email=models.EmailField(blank=True)
    location=models.CharField(max_length=100)
    landmark=models.CharField(max_length=300)
    recipient_name=models.CharField(max_length=120,blank=True)
    recipient_phone=models.CharField(max_length=12,blank=True)
    notes=models.TextField(blank=True)
    delivery_fee=models.PositiveIntegerField()
    subtotal=models.PositiveIntegerField()
    discount=models.PositiveIntegerField(default=0)
    payment_method=models.CharField(max_length=12)
    status=models.CharField(max_length=30,default='pending_payment')
    amount_paid=models.PositiveIntegerField(default=0)
    expires_at=models.DateTimeField()
    stock_deducted=models.BooleanField(default=False)
    rider=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL,related_name='deliveries')
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    @property
    def total(self): return self.subtotal+self.delivery_fee-self.discount
    @property
    def due_now(self): return self.delivery_fee if self.payment_method=='cod' else self.total
class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items')
    variant=models.ForeignKey(Variant,on_delete=models.PROTECT)
    name=models.CharField(max_length=160)
    colour=models.CharField(max_length=40)
    size=models.CharField(max_length=20)
    quantity=models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price=models.PositiveIntegerField()
    cost=models.PositiveIntegerField(default=0)
class Reservation(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='reservations')
    variant=models.ForeignKey(Variant,on_delete=models.CASCADE)
    quantity=models.PositiveIntegerField()
    expires_at=models.DateTimeField()
    active=models.BooleanField(default=True)
class Payment(models.Model):
    order=models.ForeignKey(Order,on_delete=models.PROTECT,related_name='payments')
    reference=models.CharField(max_length=80,unique=True)
    callback_secret=models.CharField(max_length=64,default=token)
    checkout_id=models.CharField(max_length=100,unique=True,null=True,blank=True)
    receipt=models.CharField(max_length=50,unique=True,null=True,blank=True)
    amount=models.PositiveIntegerField()
    status=models.CharField(max_length=20,default='pending')
    description=models.TextField(blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
class StockMovement(models.Model):
    variant=models.ForeignKey(Variant,on_delete=models.PROTECT)
    delta=models.IntegerField()
    reason=models.TextField()
    actor=models.ForeignKey(User,on_delete=models.SET_NULL,null=True)
    created_at=models.DateTimeField(auto_now_add=True)
class Activity(models.Model):
    actor=models.ForeignKey(User,on_delete=models.SET_NULL,null=True)
    action=models.CharField(max_length=200)
    detail=models.JSONField(default=dict)
    created_at=models.DateTimeField(auto_now_add=True)
class Notification(models.Model):
    phone=models.CharField(max_length=12)
    message=models.TextField()
    sent=models.BooleanField(default=False)
    attempts=models.PositiveIntegerField(default=0)
    created_at=models.DateTimeField(auto_now_add=True)
class StockAlert(models.Model):
    variant=models.ForeignKey(Variant,on_delete=models.CASCADE)
    phone=models.CharField(max_length=12)
    notified=models.BooleanField(default=False)
class Promotion(models.Model):
    code=models.CharField(max_length=30,unique=True)
    percent=models.PositiveIntegerField(default=0)
    active=models.BooleanField(default=True)
    expires_at=models.DateTimeField(null=True,blank=True)
class Refund(models.Model):
    order=models.ForeignKey(Order,on_delete=models.PROTECT)
    amount=models.PositiveIntegerField()
    reason=models.TextField()
    status=models.CharField(max_length=20,default='requested')
    reference=models.CharField(max_length=80,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
class Expense(models.Model):
    description=models.CharField(max_length=200)
    amount=models.PositiveIntegerField()
    created_at=models.DateTimeField(auto_now_add=True)
class PhoneCode(models.Model):
    phone=models.CharField(max_length=12)
    digest=models.CharField(max_length=128)
    expires_at=models.DateTimeField()
    attempts=models.PositiveIntegerField(default=0)
    used=models.BooleanField(default=False)
    created_at=models.DateTimeField(auto_now_add=True)
