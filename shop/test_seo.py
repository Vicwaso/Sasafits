import json,re
from django.test import TestCase,override_settings
from django.utils.html import escape
from .models import Category,Product,Variant
from .seo import product_path

@override_settings(SITE_URL='https://shop.sasafits.test',SITE_INDEXABLE=True,DEBUG=True)
class SeoTests(TestCase):
    def setUp(self):
        self.category=Category.objects.create(name='Tops')
        self.product=Product.objects.create(name='Rose Everyday Top',code='SFL-SEO',description='A softly styled everyday top.',category=self.category,price=2400,sale_price=2100,status='active',images=['https://images.example.test/rose-top.jpg'])
        self.variant=Variant.objects.create(product=self.product,colour='Rose',size='M',stock=3)
    def schema(self,response):
        match=re.search(r'<script id="sfl-schema" type="application/ld\+json">(.*?)</script>',response.content.decode(),re.S)
        self.assertIsNotNone(match)
        return json.loads(match.group(1))['@graph']
    def test_product_metadata_exists_in_initial_html(self):
        path=product_path(self.product)
        response=self.client.get(path)
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'<title>Rose Everyday Top | Sasa Fits Line Nairobi</title>')
        self.assertContains(response,'rel="canonical" href="https://shop.sasafits.test'+path+'"')
        self.assertContains(response,'property="og:image" content="https://images.example.test/rose-top.jpg"')
        schema=next(x for x in self.schema(response) if x['@type']=='Product')
        self.assertEqual(schema['offers']['price'],'2100')
        self.assertEqual(schema['offers']['priceCurrency'],'KES')
        self.assertEqual(schema['offers']['availability'],'https://schema.org/InStock')
        self.assertNotIn('aggregateRating',schema)
    def test_sold_out_product_remains_accessible_and_honest(self):
        self.variant.stock=0;self.variant.save()
        response=self.client.get(product_path(self.product))
        schema=next(x for x in self.schema(response) if x['@type']=='Product')
        self.assertEqual(schema['offers']['availability'],'https://schema.org/OutOfStock')
        self.assertEqual(self.client.get(f'/api/products/{self.product.pk}/').status_code,200)
        self.assertEqual(self.client.get('/api/catalog/').json()['products'],[])
    def test_old_product_url_redirects_to_clean_permalink(self):
        response=self.client.get(f'/product/{self.product.pk}')
        self.assertEqual(response.status_code,301)
        self.assertEqual(response['Location'],product_path(self.product))
    def test_private_pages_noindex_and_no_customer_schema(self):
        for path in ['/staff','/checkout','/cart','/account','/order/SFL-PRIVATE']:
            response=self.client.get(path)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response['X-Robots-Tag'],'noindex,nofollow')
            self.assertEqual(self.schema(response),[])
    def test_unknown_and_hidden_products_are_real_404s(self):
        self.product.status='hidden';self.product.save()
        for path in [product_path(self.product),'/product/999999/item','/missing-page']:
            response=self.client.get(path)
            self.assertEqual(response.status_code,404)
            self.assertContains(response,'noindex,nofollow',status_code=404)
    def test_sitemap_uses_host_and_excludes_private_or_hidden_pages(self):
        xml=self.client.get('/sitemap.xml').content.decode()
        self.assertIn('https://shop.sasafits.test'+product_path(self.product),xml)
        self.assertNotIn('/staff',xml);self.assertNotIn('/checkout',xml)
        self.product.status='hidden';self.product.save()
        self.assertNotIn(product_path(self.product),self.client.get('/sitemap.xml').content.decode())
        robots=self.client.get('/robots.txt').content.decode()
        self.assertIn('Sitemap: https://shop.sasafits.test/sitemap.xml',robots)
        self.assertIn('Disallow: /order/',robots)
    @override_settings(SITE_INDEXABLE=False)
    def test_unlaunched_shop_is_not_indexed(self):
        self.assertContains(self.client.get('/'),'name="robots" content="noindex,follow"')
        self.assertNotIn('<url>',self.client.get('/sitemap.xml').content.decode())
    def test_product_text_cannot_break_out_of_json_ld(self):
        self.product.description='Soft top </script><script>alert(1)</script>'
        self.product.save()
        response=self.client.get(product_path(self.product))
        self.assertNotIn(b'</script><script>alert(1)',response.content)
        schema=next(x for x in self.schema(response) if x['@type']=='Product')
        self.assertEqual(schema['description'],self.product.description)

    def test_category_names_with_spaces_do_not_redirect_forever(self):
        Category.objects.create(name='Soft Layers')
        response=self.client.get('/shop/Soft%20Layers')
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'/shop/Soft%20Layers')
