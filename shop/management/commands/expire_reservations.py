from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from shop.models import Order
class Command(BaseCommand):
    help='Release unpaid reservations. Schedule every minute.'
    def handle(self,*args,**options):
        count=0
        for pk in Order.objects.filter(expires_at__lte=timezone.now(),status__in=['pending_payment','awaiting_delivery_fee']).values_list('pk',flat=True):
            with transaction.atomic():
                o=Order.objects.select_for_update().get(pk=pk)
                if o.stock_deducted or o.status not in ['pending_payment','awaiting_delivery_fee']:continue
                o.reservations.update(active=False);o.status='expired';o.save();count+=1
        self.stdout.write(f'Expired {count} unpaid orders')
