from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import *
# Native control room is restricted to super admins. Operational roles use scoped APIs.
admin.site.has_permission=lambda request: request.user.is_active and request.user.is_superuser
admin.site.site_header='SASA FITS LINE · Control room'
class VariantInline(admin.TabularInline): model=Variant;extra=1
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display=['code','name','category','price','status'];list_filter=['status','category'];search_fields=['name','code'];inlines=[VariantInline]
    def save_model(self,request,obj,form,change):
        super().save_model(request,obj,form,change)
        Activity.objects.create(actor=request.user,action='Product saved in control room',detail={'product':obj.code})
class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
for model in [Order,OrderItem,Payment,StockMovement,Activity,Notification]:admin.site.register(model,ReadOnlyAdmin)
for model in [Category,DeliveryLocation,BlockedPhone,Profile,Promotion,Refund,Expense,StockAlert]:admin.site.register(model)
