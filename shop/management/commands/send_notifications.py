from django.core.management.base import BaseCommand,CommandError
import requests
from shop.models import Notification
from shop.messaging import configured,send
class Command(BaseCommand):
    help="Send up to 100 queued messages through Africa's Talking or an HTTPS adapter."
    def handle(self,*args,**options):
        if not configured():raise CommandError('Configure an SMS provider. Messages remain queued.')
        for n in Notification.objects.filter(sent=False,attempts__lt=5).order_by('id')[:100]:
            # Expired OTPs must never arrive after a newer code has been requested.
            from django.utils import timezone
            from datetime import timedelta
            if n.message.startswith('Your SASA FITS LINE code') and n.created_at<timezone.now()-timedelta(minutes=5):
                n.attempts=5;n.save(update_fields=['attempts']);continue
            n.attempts+=1;n.save(update_fields=['attempts'])
            try:
                send(n);n.sent=True;n.save(update_fields=['sent'])
            except (requests.RequestException,ValueError):self.stderr.write(f'Message {n.pk} pending retry')
