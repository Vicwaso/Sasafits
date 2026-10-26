import getpass
import pyotp
from django.core.management.base import BaseCommand,CommandError
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from shop.models import Profile
class Command(BaseCommand):
    help='Create a staff account interactively. Password is never passed on the command line.'
    def add_arguments(self,p):
        p.add_argument('username');p.add_argument('--role',required=True,choices=['super','sales','inventory','dispatcher','rider','accountant'])
    def handle(self,*args,**o):
        if User.objects.filter(username=o['username']).exists():raise CommandError('Username already exists.')
        password=getpass.getpass('Password: ')
        if password!=getpass.getpass('Repeat password: '):raise CommandError('Passwords do not match.')
        user=User(username=o['username'],is_staff=True,is_superuser=o['role']=='super')
        try:validate_password(password,user)
        except ValidationError as e:raise CommandError(' '.join(e.messages))
        secret=pyotp.random_base32() if o['role']=='super' else ''
        if secret:
            self.stdout.write('Add this to your authenticator now. Keep it private:')
            self.stdout.write(pyotp.TOTP(secret).provisioning_uri(name=o['username'],issuer_name='SASA FITS LINE'))
            if not pyotp.TOTP(secret).verify(getpass.getpass('Current authenticator code: '),valid_window=1):raise CommandError('Code not verified. No account created.')
        user.set_password(password);user.save();Profile.objects.create(user=user,role=o['role'],totp_secret=secret)
        self.stdout.write('Staff account created.')
