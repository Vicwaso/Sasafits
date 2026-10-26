from django.core.management.base import BaseCommand,CommandError
from django.conf import settings
import requests
from shop.models import Notification
class Command(BaseCommand):
    help='Send queued messages via a configured HTTPS SMS adapter.'
    def handle(self,*args,**options):
        if not settings.SMS_WEBHOOK_URL.startswith('https://'):raise CommandError('Configure SMS_WEBHOOK_URL and SMS_WEBHOOK_TOKEN. Messages remain queued.')
        for n in Notification.objects.filter(sent=False,attempts__lt=5):
            n.attempts+=1;n.save()
            try:
                r=requests.post(settings.SMS_WEBHOOK_URL,json={'to':n.phone,'message':n.message,'idempotency_key':f'sfl-{n.pk}'},headers={'Authorization':'Bearer '+settings.SMS_WEBHOOK_TOKEN},timeout=15)
                r.raise_for_status();n.sent=True;n.save()
            except requests.RequestException:self.stderr.write(f'Message {n.pk} pending retry')
