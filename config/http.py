import re
from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.http import HttpResponse, HttpResponsePermanentRedirect, JsonResponse
from django.db import DatabaseError
from django.views.decorators.http import require_GET

def static_headers(headers,path,url):
    if str(path).endswith('.html'):
        headers['Cache-Control']='no-store'
    elif re.search(r'/assets/[^/]+-[A-Za-z0-9_-]{8,}\.(?:css|js)$',url):
        headers['Cache-Control']='public, max-age=31536000, immutable'

@require_GET
def frontend(request):
    index=settings.BASE_DIR/'dist'/'index.html'
    if not index.is_file():
        return HttpResponse('The storefront build is missing. Run the frontend build before starting the host.',status=503)
    from shop.seo import render_seo
    from urllib.parse import unquote
    path=unquote(request.path).rstrip('/') or '/'
    try:head,body,status,redirect,robots=render_seo(request,path)
    except DatabaseError:
        response=HttpResponse('The shop is temporarily unavailable. Please try again shortly.',status=503)
        response['X-Robots-Tag']='noindex, nofollow'
        return response
    if redirect or request.path!=(path if path!='/' else '/'):
        return HttpResponsePermanentRedirect(redirect or path)
    content=index.read_text(encoding='utf-8')
    content=re.sub(r'<!--SEO-START-->[\s\S]*?<!--SEO-END-->',lambda m:'<!--SEO-START-->'+head+'<!--SEO-END-->',content)
    content=re.sub(r'<!--CONTENT-START-->[\s\S]*?<!--CONTENT-END-->',lambda m:'<!--CONTENT-START-->'+body+'<!--CONTENT-END-->',content)
    response=HttpResponse(content,status=status,content_type='text/html; charset=utf-8')
    response['Cache-Control']='no-store'
    if robots.startswith('noindex'):response['X-Robots-Tag']=robots
    return response

@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM django_migrations WHERE app = 'shop'")
            if not cursor.fetchone()[0]:raise RuntimeError('Migrations pending')
        cache.set('readiness','ready',10)
        if cache.get('readiness')!='ready':raise RuntimeError('Cache unavailable')
    except Exception:
        return JsonResponse({'status':'not_ready'},status=503)
    return JsonResponse({'status':'ready'})
