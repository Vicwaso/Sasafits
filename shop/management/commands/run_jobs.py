import time
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection,close_old_connections
from shop.messaging import configured
class Command(BaseCommand):
    help='Expire reservations and flush notification outbox once per minute.'
    def add_arguments(self,p):p.add_argument('--once',action='store_true')
    def handle(self,*args,**options):
        while True:
            locked=False
            try:
                if connection.vendor=='postgresql':
                    with connection.cursor() as c:
                        c.execute('SELECT pg_try_advisory_lock(78237120)');locked=c.fetchone()[0]
                else:locked=True
                if locked:
                    call_command('expire_reservations',stdout=self.stdout)
                    if configured():call_command('send_notifications',stdout=self.stdout,stderr=self.stderr)
            except Exception:
                self.stderr.write('Background job failed; it will retry next minute. Check service logs and database health.')
                if options['once']:raise
            finally:
                if locked and connection.vendor=='postgresql':
                    try:
                        with connection.cursor() as c:c.execute('SELECT pg_advisory_unlock(78237120)')
                    except Exception:pass
                close_old_connections()
            if options['once']:break
            time.sleep(60)
