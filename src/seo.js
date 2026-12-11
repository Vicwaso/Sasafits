import pages from './seo-pages.json';
export function productPath(p){return p.url_path||('/product/'+p.id+'/'+(p.name.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'')||'item'))}
export const isProductPhoto = url => typeof url === 'string' && !!url && !url.startsWith('/assets/preview/');
export const productPhotos = product => (product?.images || []).filter(isProductPhoto);
const privatePath=path=>/^\/(staff|cart|checkout|account|wishlist|order)(?:\/|$)/.test(path);
const absolute=(path,base)=>new URL(path,base+'/').href;
function meta(name,content,property=false){const attr=property?'property':'name';let el=document.head.querySelector('meta['+attr+'="'+name+'"]');if(!el){el=document.createElement('meta');el.setAttribute(attr,name);document.head.append(el)}el.content=content}
export function applySeo(path,data){
 const base=(data.site_url||import.meta.env.VITE_SITE_URL||location.origin).replace(/\/$/,'');
 let page=pages[path],product=null,status=200;
 if(path.startsWith('/product/')){product=data.products.find(p=>p.id===Number(path.split('/')[2]));if(product)page={title:product.name+' | Sasa Fits Line Nairobi',description:product.description.slice(0,158),heading:product.name};else status=404}
 if(path.startsWith('/shop/')&&!page){const name=decodeURIComponent(path.split('/')[2]);if(['Tops','Bottoms','Jackets','Shoes','Accessories','Kids',...(data.categories||[])].includes(name))page={title:name+' in Nairobi | Sasa Fits Line',description:'Shop '+name.toLowerCase()+' at Sasa Fits Line, with M-Pesa and same-day delivery within Nairobi.'}}
 const privatePage=privatePath(path),indexable=data.site_indexable===true&&!data.demo&&!privatePage&&!!page;
 if(!page)page={title:privatePage?'Your Sasa Fits Line':'Page not found | Sasa Fits Line',description:privatePage?'Your private Sasa Fits Line shopping and order details.':'This page could not be found. Explore the Sasa Fits Line shop.'};
 document.title=page.title;meta('description',page.description);meta('robots',indexable?'index,follow,max-image-preview:large':privatePage?'noindex,nofollow':'noindex,follow');
 const canonical=absolute(product?productPath(product):path.split('?')[0],base);let link=document.head.querySelector('link[rel="canonical"]');if(privatePage){link?.remove()}else{if(!link){link=document.createElement('link');link.rel='canonical';document.head.append(link)}link.href=canonical}
 const photos = productPhotos(product);
 const image=absolute(photos[0]||'/assets/sasa-fits-line-logo-v2.png',base);
 for(const [key,value]of Object.entries({'og:title':page.title,'og:description':page.description,'og:url':canonical,'og:image':image,'og:site_name':'Sasa Fits Line','og:type':product?'product':'website','og:locale':'en_KE'}))meta(key,value,true);
 for(const [key,value]of Object.entries({'twitter:card':'summary_large_image','twitter:title':page.title,'twitter:description':page.description,'twitter:image':image}))meta(key,value);
 const graphs=[];if(!privatePage&&status!==404){graphs.push({'@type':'Organization','@id':base+'/#organization',name:'Sasa Fits Line',url:base+'/',logo:absolute('/assets/sasa-fits-line-icon-v2.png',base)});graphs.push({'@type':'WebSite','@id':base+'/#website',name:'Sasa Fits Line',url:base+'/'});if(product&&!data.demo){const available=product.variants.some(v=>v.available>0);const schema={'@type':'Product',name:product.name,description:product.description,sku:product.code,url:canonical,brand:{'@type':'Brand',name:'Sasa Fits Line'},offers:{'@type':'Offer',priceCurrency:'KES',price:String(product.sale_price||product.price),availability:'https://schema.org/'+(available?'InStock':'OutOfStock'),url:canonical}};if(photos.length)schema.image=photos.map(i=>absolute(i,base));graphs.push(schema)}}
 let script=document.getElementById('sfl-schema');if(!script){script=document.createElement('script');script.type='application/ld+json';script.id='sfl-schema';document.head.append(script)}script.textContent=JSON.stringify({'@context':'https://schema.org','@graph':graphs}).replace(/</g,String.fromCharCode(92)+'u003c');
}
