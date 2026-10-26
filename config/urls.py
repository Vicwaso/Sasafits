from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.http import HttpResponse
urlpatterns=[path('api/',include('shop.urls')),path(settings.ADMIN_PATH+'/',admin.site.urls),path('robots.txt',lambda r: HttpResponse('User-agent: *\nDisallow: /staff\nDisallow: /'+settings.ADMIN_PATH+'/',content_type='text/plain'))]
