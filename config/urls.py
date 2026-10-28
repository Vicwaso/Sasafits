from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.http import HttpResponse
from config.http import frontend, health
from shop.seo import sitemap, robots
urlpatterns=[path('api/',include('shop.urls')),path(settings.ADMIN_PATH+'/',admin.site.urls),path('health/',health),path('robots.txt',robots),path('sitemap.xml',sitemap),re_path(r'^(?!api/|static/|assets/|health/).*$',frontend)]
