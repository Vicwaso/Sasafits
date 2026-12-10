from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Apply migrations and prepare the shared cache before Gunicorn starts.'

    def handle(self, *args, **options):
        if connection.vendor != 'postgresql':
            raise CommandError('Cloudflare deployment requires PostgreSQL.')

        # A separate database session keeps the lock across Django migration transactions.
        database = connection.Database.connect(**connection.get_connection_params())
        try:
            with database.cursor() as cursor:
                cursor.execute('SELECT pg_advisory_lock(78237121)')
            call_command('migrate', interactive=False, stdout=self.stdout)
            call_command('createcachetable', stdout=self.stdout)
        finally:
            database.close()
