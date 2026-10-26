import json
from pathlib import Path
from django.core.management.base import BaseCommand,CommandError
from django.conf import settings
from shop.models import Category,Product,Variant,DeliveryLocation
class Command(BaseCommand):
    help='Load clearly fictional sample catalogue and provisional delivery fees. Never creates staff passwords.'
    def handle(self,*args,**options):
        if not settings.DEBUG:raise CommandError('Sample data is only allowed with DEBUG=1.')
        data=json.loads((settings.BASE_DIR/'src'/'sample.json').read_text(encoding='utf-8'))
        for row in data['products']:
            cat,_=Category.objects.get_or_create(name=row['category'])
            p,created=Product.objects.get_or_create(code=row['code'],defaults={k:row[k] for k in ['name','description','price','sale_price','images','tags','status']}|{'category':cat,'cost':row['price']//2})
            if created:
                for v in row['variants']:Variant.objects.create(id=v['id'],product=p,colour=v['colour'],size=v['size'],stock=v['stock'])
        for row in data['locations']:DeliveryLocation.objects.get_or_create(name=row['name'],defaults={'fee':row['fee'],'active':True,'eta':row['eta']})
        self.stdout.write('Loaded sample products and provisional rates. Replace before launch.')
