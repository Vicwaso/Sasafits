# SEO included in the code

Public pages use normal URLs such as /shop/Tops and /product/8/weekend-knit. Old /#/ links are upgraded in the browser. The frontend uses the History API and crawlable anchor links; direct requests and refreshes are handled by Django.

Django renders each page's title, description, canonical URL, robots directive, Open Graph/Twitter metadata and JSON-LD into the initial HTML. Readable page/product content and product links are included before React loads. React updates metadata during navigation. The shared page copy is in src/seo-pages.json; server logic is in shop/seo.py and client updates are in src/seo.js.

Included structured data: Organization, WebSite, BreadcrumbList and real Product/Offer data. Product price, KES currency, SKU and stock availability come from the database. No invented reviews, ratings, tax claims, delivery promises or social accounts are added. Hidden/draft products and unknown pages return a real 404. An active sold-out product can retain its permalink with OutOfStock schema while staying out of stock listings and the sitemap.

The XML sitemap is /sitemap.xml. It contains public content, actual categories and active in-stock product permalinks. /robots.txt points to it when indexing is enabled. Cart, checkout, order tracking, account, wishlist and staff pages are excluded and carry noindex directives. The staff interface also uses nofollow. The static visual preview is deliberately noindex and its sample products do not receive genuine product markup.

## Set the final domain

scripts/init_host.py fills SITE_URL from your domain. Before launching on the real public domain set:

    SITE_URL=https://YOUR_REAL_DOMAIN
    SITE_INDEXABLE=1

Restart the web and worker services and run check_host --launch. Indexing stays disabled until this explicit switch, so a staging/unfinished shop is not accidentally advertised in search. Changing a switch does not submit the site to Google or guarantee ranking.

Submit the actual domain's /sitemap.xml in your own Google Search Console account after launch. Validate an actual product URL in Google's Rich Results Test and URL Inspection. Search Console ownership, DNS, domain registration and live submission have not been performed from this project.

The social share card is public/assets/social-v2.png, rendered from your supplied v2 logo. Products share their own stored image. Optional SHOP_INSTAGRAM and SHOP_TIKTOK values populate the social strip and Organization sameAs links when valid HTTPS URLs are configured. Hero photography uses a product tagged featured, falling back to the first active product or your brand icon. The visual preview uses explicitly illustrative garment assets until your real stock photos are added.

Design references: your Draft 4 plan and v2 brand board. Search implementation follows [Google's JavaScript SEO guidance](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics), [URL guidance](https://developers.google.com/search/docs/crawling-indexing/url-structure) and [product structured-data guidance](https://developers.google.com/search/docs/appearance/structured-data/product-snippet).
