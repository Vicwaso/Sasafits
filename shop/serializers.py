from rest_framework import serializers
from .models import *
from .services import available
class VariantSerializer(serializers.ModelSerializer):
    available=serializers.SerializerMethodField()
    def get_available(self,obj): return available(obj)
    class Meta: model=Variant;fields=['id','colour','size','stock','available']
class ProductSerializer(serializers.ModelSerializer):
    url_path=serializers.SerializerMethodField()
    def get_url_path(self,obj):
        from .seo import product_path
        return product_path(obj)
    variants=VariantSerializer(many=True,read_only=True)
    category=serializers.CharField(source='category.name',read_only=True)
    class Meta: model=Product;fields=['url_path','id','code','name','description','category','price','sale_price','images','tags','variants','status']
class LocationSerializer(serializers.ModelSerializer):
    class Meta: model=DeliveryLocation;fields=['id','name','fee','active','eta'];read_only_fields=['eta']
class ItemSerializer(serializers.ModelSerializer):
    class Meta: model=OrderItem;fields=['name','colour','size','quantity','price']
class OrderSerializer(serializers.ModelSerializer):
    items=ItemSerializer(many=True,read_only=True)
    total=serializers.IntegerField(read_only=True)
    due_now=serializers.IntegerField(read_only=True)
    class Meta: model=Order;fields=['id','number','name','phone','location','landmark','recipient_name','recipient_phone','notes','subtotal','discount','delivery_fee','total','due_now','payment_method','status','amount_paid','expires_at','created_at','items','rider_id']
