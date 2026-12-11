"""Server-rendered SEO for the public React pages. No private order data is used."""
import json,re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote,urljoin
from django.conf import settings
from django.http import HttpResponse
from django.utils.html import escape
from django.utils.encoding import iri_to_uri
from django.utils.text import slugify
from django.utils.timezone import localdate
from .models import Product,Category
from .services import available

PRIVATE=re.compile(r'^/(staff|cart|checkout|account|wishlist|order)(?:/|$)')

@lru_cache(maxsize=1)
def pages():
    return json.loads((Path(__file__).resolve().parent.parent/'src'/'seo-pages.json').read_text(encoding='utf-8'))

def product_path(product):
    return f'/product/{product.pk}/{slugify(product.name) or "item"}'

def base_url(request):
    return (settings.SITE_URL or request.build_absolute_uri('/')).rstrip('/')

def absolute(path,base):return iri_to_uri(urljoin(base+'/',path))

def resolve_page(path):
    page=pages().get(path)
    product=None;status=200;redirect=None
    if path.startswith('/product/'):
        match=re.fullmatch(r'/product/(\d+)(?:/[^/]+)?',path)
        product=Product.objects.filter(pk=int(match.group(1)),status='active').select_related('category').prefetch_related('variants').first() if match else None
        if product:
            page={'title':product.name+' | Sasa Fits Line Nairobi','description':product.description[:158],'heading':product.name}
            if path!=product_path(product):redirect=product_path(product)
        else:status=404
    elif path.startswith('/shop/') and not page:
        name=path.split('/')[2]
        category=Category.objects.filter(name__iexact=name).first()
        if category:
            canonical='/shop/'+quote(category.name)
            if path!='/shop/'+category.name:redirect=canonical
            page={'title':category.name+' in Nairobi | Sasa Fits Line','description':'Shop '+category.name.lower()+' at Sasa Fits Line, with M-Pesa and same-day delivery within Nairobi.','heading':category.name}
        else:status=404
    private=bool(PRIVATE.match(path))
    if not page and not private:status=404
    return page or {'title':'Your Sasa Fits Line' if private else 'Page not found | Sasa Fits Line','description':'Your private Sasa Fits Line shopping and order details.' if private else 'This page could not be found. Explore the Sasa Fits Line shop.','heading':'Your Sasa Fits Line' if private else 'Page not found'},product,status,redirect,private

def json_script(data):
    text=json.dumps(data,ensure_ascii=False)
    for char in '<>&':text=text.replace(char,chr(92)+'u'+format(ord(char),'04x'))
    return '<script id="sfl-schema" type="application/ld+json">'+text+'</script>'

def render_seo(request,path):
    page,product,status,redirect,private=resolve_page(path)
    base=base_url(request);canonical=absolute(product_path(product) if product else path,base)
    indexable=settings.SITE_INDEXABLE and status==200 and not private
    robots='index,follow,max-image-preview:large' if indexable else ('noindex,nofollow' if private or status==404 else 'noindex,follow')
    photos = [url for url in product.images if isinstance(url, str) and url and not url.startswith('/assets/preview/')] if product else []
    image=absolute(photos[0] if photos else '/assets/sasa-fits-line-logo-v2.png',base)
    head=['<title>'+str(escape(page['title']))+'</title>','<meta name="description" content="'+str(escape(page['description']))+'"/>','<meta name="robots" content="'+robots+'"/>']
    if not private:head.append('<link rel="canonical" href="'+str(escape(canonical))+'"/>')
    properties={'og:title':page['title'],'og:description':page['description'],'og:type':'product' if product else 'website','og:url':canonical,'og:image':image,'og:site_name':'Sasa Fits Line','og:locale':'en_KE'}
    for key,value in properties.items():head.append('<meta property="'+key+'" content="'+str(escape(value))+'"/>')
    for key,value in {'twitter:card':'summary_large_image','twitter:title':page['title'],'twitter:description':page['description'],'twitter:image':image}.items():head.append('<meta name="'+key+'" content="'+str(escape(value))+'"/>')
    graphs=[]
    if not private and status==200:
        organization={'@type':'Organization','@id':base+'/#organization','name':'Sasa Fits Line','url':base+'/','logo':absolute('/assets/sasa-fits-line-icon-v2.png',base)}
        socials=[u for u in [settings.SHOP_INSTAGRAM,settings.SHOP_TIKTOK] if u.startswith('https://')]
        if socials:organization['sameAs']=socials
        graphs=[organization,{'@type':'WebSite','@id':base+'/#website','name':'Sasa Fits Line','url':base+'/'}]
        crumbs=[{'@type':'ListItem','position':1,'name':'Home','item':base+'/'}]
        if path!='/':crumbs.append({'@type':'ListItem','position':2,'name':'Shop' if path.startswith(('/shop','/product/')) else page['heading'],'item':absolute('/shop' if product else path,base)})
        if product:
            schema={'@type':'Product','name':product.name,'description':product.description,'sku':product.code,'url':canonical,'brand':{'@type':'Brand','name':'Sasa Fits Line'},'offers':{'@type':'Offer','priceCurrency':'KES','price':str(product.sale_price or product.price),'availability':'https://schema.org/'+('InStock' if any(available(v)>0 for v in product.variants.all()) else 'OutOfStock'),'url':canonical}}
            if photos:schema['image']=[absolute(url,base) for url in photos]
            graphs.append(schema)
            crumbs.append({'@type':'ListItem','position':3,'name':product.name,'item':canonical})
        graphs.append({'@type':'BreadcrumbList','itemListElement':crumbs})
    head.append(json_script({'@context':'https://schema.org','@graph':graphs}))
    # Visible content before React loads, also useful without JavaScript.
    body='<main><h1>'+str(escape(page['heading']))+'</h1><p>'+str(escape(page['description']))+'</p>'
    if product:
        body+='<p>'+str(escape(product.description))+'</p><p>KES '+str(product.sale_price or product.price)+'</p>'
        if photos:body+='<img width="600" height="750" src="'+str(escape(absolute(photos[0],base)))+'" alt="'+str(escape(product.name))+'"/>'
    elif not private and status==200 and (path.startswith('/shop') or path=='/'):
        products=Product.objects.filter(status='active',variants__stock__gt=0).distinct().order_by('-created_at')
        if path.startswith('/shop/') and path!='/shop/New':products=products.filter(category__name__iexact=path.split('/')[2])
        if path=='/shop/New':products=products.filter(tags__contains=['new']) if product_database_supports_json() else products.filter(tags__icontains='new')
        body+='<ul>'+''.join('<li><a href="'+str(escape(product_path(p)))+'">'+str(escape(p.name))+'</a> — KES '+str(p.sale_price or p.price)+'</li>' for p in products[:48])+'</ul>'
    body+='<p><a href="/shop">Explore the shop</a> · <a href="/page/contact">Contact Sasa</a></p></main>'
    return '\n'.join(head),body,status,redirect,robots

def product_database_supports_json():
    from django.db import connection
    return connection.vendor=='postgresql'

def sitemap(request):
    base=base_url(request)
    entries=[]
    if settings.SITE_INDEXABLE:
        entries=[(path,None) for path in pages()]
        entries.extend(('/shop/'+quote(category.name),None) for category in Category.objects.filter(product__status='active',product__variants__stock__gt=0).distinct())
        entries.extend((product_path(p),None) for p in Product.objects.filter(status='active',variants__stock__gt=0).distinct())
    text='<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    for path,modified in dict(entries).items():text+='<url><loc>'+str(escape(absolute(path,base)))+'</loc></url>'
    text+='</urlset>'
    return HttpResponse(text,content_type='application/xml; charset=utf-8')

def robots(request):
    lines=['User-agent: *','Disallow: /api/','Disallow: /staff','Disallow: /cart','Disallow: /checkout','Disallow: /account','Disallow: /wishlist','Disallow: /order/','Disallow: /health/','Disallow: /'+settings.ADMIN_PATH+'/']
    if settings.SITE_INDEXABLE:lines+=['Sitemap: '+base_url(request)+'/sitemap.xml']
    return HttpResponse('\n'.join(lines)+'\n',content_type='text/plain; charset=utf-8')
