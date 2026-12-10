import os
from pathlib import Path
import dj_database_url
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv('DEBUG', '1') == '1'
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'local-development-only-change-before-launch')
if not DEBUG and (len(SECRET_KEY)<50 or SECRET_KEY.startswith(('local-','replace-'))):
    raise RuntimeError('Set a random DJANGO_SECRET_KEY of at least 50 characters before production')
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,testserver').split(',')
INSTALLED_APPS = ['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','rest_framework','corsheaders','shop']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','corsheaders.middleware.CorsMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','shop.middleware.ControlRoomSecurity','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'config.wsgi.application'
if not DEBUG and not os.getenv('DATABASE_URL','').startswith(('postgres://','postgresql://')):
    raise RuntimeError('Production requires a PostgreSQL DATABASE_URL; SQLite is development-only')
DATABASES = {'default': dj_database_url.config(default=f'sqlite:///{BASE_DIR / "db.sqlite3"}', conn_max_age=60,conn_health_checks=True)}
AUTH_PASSWORD_VALIDATORS = [{'NAME':'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},{'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator'},{'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'},{'NAME':'django.contrib.auth.password_validation.NumericPasswordValidator'}]
LANGUAGE_CODE='en-ke'
TIME_ZONE='Africa/Nairobi'
USE_TZ=True
STATIC_URL='/static/'
STATIC_ROOT=BASE_DIR/'staticfiles'
WHITENOISE_ROOT=BASE_DIR/'dist'
from config.http import static_headers
WHITENOISE_ADD_HEADERS_FUNCTION=static_headers
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
SESSION_COOKIE_AGE=1800
SESSION_SAVE_EVERY_REQUEST=True
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SECURE=not DEBUG
CSRF_COOKIE_SECURE=not DEBUG
SECURE_SSL_REDIRECT=os.getenv('SECURE_SSL_REDIRECT','0' if DEBUG else '1')=='1'
SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
SECURE_HSTS_SECONDS=31536000 if not DEBUG else 0
SECURE_CONTENT_TYPE_NOSNIFF=True
X_FRAME_OPTIONS='DENY'
CORS_ALLOWED_ORIGINS=os.getenv('CORS_ALLOWED_ORIGINS','http://127.0.0.1:5173,http://localhost:5173').split(',')
CORS_ALLOW_CREDENTIALS=True
CSRF_TRUSTED_ORIGINS=CORS_ALLOWED_ORIGINS
REDIS_URL=os.getenv('REDIS_URL','')
CLOUDFLARE_CONTAINER=os.getenv('CLOUDFLARE_CONTAINER','0')=='1'
if REDIS_URL:
    CACHES={'default':{'BACKEND':'django.core.cache.backends.redis.RedisCache','LOCATION':REDIS_URL,'KEY_PREFIX':'sfl'}}
elif CLOUDFLARE_CONTAINER:
    CACHES={'default':{'BACKEND':'django.core.cache.backends.db.DatabaseCache','LOCATION':'shop_cache','KEY_PREFIX':'sfl'}}
REST_FRAMEWORK={'DEFAULT_AUTHENTICATION_CLASSES':['rest_framework.authentication.SessionAuthentication'],'DEFAULT_THROTTLE_CLASSES':['rest_framework.throttling.AnonRateThrottle','rest_framework.throttling.UserRateThrottle'],'DEFAULT_THROTTLE_RATES':{'anon':'100/hour','user':'1000/hour','login':'10/hour','checkout':'20/hour'}}
if CLOUDFLARE_CONTAINER:
    USE_X_FORWARDED_HOST=True
    REST_FRAMEWORK['NUM_PROXIES']=1
PAYMENT_MODE=os.getenv('PAYMENT_MODE','test')
if not DEBUG and PAYMENT_MODE=='test':
    raise RuntimeError('Production requires PAYMENT_MODE=sandbox or live')
if PAYMENT_MODE not in ['test','sandbox','live']:
    raise RuntimeError('PAYMENT_MODE must be test, sandbox or live')
CHECKOUT_ENABLED=os.getenv('CHECKOUT_ENABLED','1' if DEBUG else '0')=='1'
POLICIES_APPROVED=os.getenv('POLICIES_APPROVED','0')=='1'
MPESA_CONSUMER_KEY=os.getenv('MPESA_CONSUMER_KEY','')
MPESA_CONSUMER_SECRET=os.getenv('MPESA_CONSUMER_SECRET','')
MPESA_SHORTCODE=os.getenv('MPESA_SHORTCODE','')
MPESA_PASSKEY=os.getenv('MPESA_PASSKEY','')
MPESA_CALLBACK_BASE=os.getenv('MPESA_CALLBACK_BASE','')
SHOP_WHATSAPP=os.getenv('SHOP_WHATSAPP','254111506710')
SHOP_EMAIL=os.getenv('SHOP_EMAIL','')
SMS_WEBHOOK_URL=os.getenv('SMS_WEBHOOK_URL','')
SMS_WEBHOOK_TOKEN=os.getenv('SMS_WEBHOOK_TOKEN','')
ADMIN_PATH=os.getenv('ADMIN_PATH','staff-console-7f3a')

SMS_PROVIDER=os.getenv('SMS_PROVIDER','webhook')
AT_USERNAME=os.getenv('AT_USERNAME','')
AT_API_KEY=os.getenv('AT_API_KEY','')
AT_SENDER_ID=os.getenv('AT_SENDER_ID','')

SITE_URL=os.getenv('SITE_URL','').rstrip('/')
SITE_INDEXABLE=os.getenv('SITE_INDEXABLE','0')=='1'
SHOP_INSTAGRAM=os.getenv('SHOP_INSTAGRAM','')
SHOP_TIKTOK=os.getenv('SHOP_TIKTOK','')
