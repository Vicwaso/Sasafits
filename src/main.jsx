import React,{useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {MessageCircle,Sun,Moon,ArrowUpRight,ArrowRight,ArrowLeft,ShoppingBag,Search,X,Heart,Menu,Plus,Minus,Check,SlidersHorizontal,MapPin,Phone,Truck,ShieldCheck,RefreshCw,ChevronDown,Home,User,Package,LogOut,Download,CheckCircle2,AlertCircle} from 'lucide-react';
import {api,catalog,money,saved,save,isDemo} from './api';
import './style.css';
import './theme.css';
import './brand.css';
import {applySeo,isProductPhoto,productPath,productPhotos} from './seo';
const currentPath=()=>location.pathname.replace(/\/+$/,'')||'/';
const go=path=>{history.pushState({},'',path);dispatchEvent(new PopStateEvent('popstate'));window.scrollTo(0,0)};
const statusText=s=>s.replaceAll('_',' ').replace(/^./,x=>x.toUpperCase());
function ThemeToggle(){
 const [dark,setDark]=useState(()=>{try{return localStorage.getItem('sfl-theme')==='dark'}catch{return false}});
 useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light';try{localStorage.setItem('sfl-theme',dark?'dark':'light')}catch{}},[dark]);
 return <button type="button" className="theme-toggle" onClick={()=>setDark(!dark)} aria-label={dark?'Switch to light mode':'Switch to dark mode'} title={dark?'Light mode':'Dark mode'} aria-pressed={dark}>{dark?<Sun size={20}/>:<Moon size={20}/>}</button>;
}
function App(){
 const [loadError,setLoadError]=useState('');
 const [extraProduct,setExtraProduct]=useState(null);
 const [data,setData]=useState(null),[route,setRoute]=useState(currentPath()),[cart,setCart]=useState(saved('cart',[])),[wish,setWish]=useState(saved('wish',[])),[search,setSearch]=useState(''),[searching,setSearching]=useState(false),[toast,setToast]=useState(''),[menu,setMenu]=useState(false);
 useEffect(()=>{catalog().then(setData).catch(e=>setLoadError(e.message));const onPath=()=>{setRoute(currentPath());setMenu(false)};addEventListener('popstate',onPath);const onClick=e=>{const a=e.target.closest?.('a[href]');if(!a||e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||a.target||a.hasAttribute('download'))return;const u=new URL(a.href,location.href);if(u.hash)return;if(u.origin===location.origin&&!u.pathname.startsWith('/api/')&&!u.pathname.startsWith('/assets/')){e.preventDefault();go(u.pathname+u.search)}};document.addEventListener('click',onClick);return()=>{removeEventListener('popstate',onPath);document.removeEventListener('click',onClick)}},[]);
 useEffect(()=>save('cart',cart),[cart]);useEffect(()=>save('wish',wish),[wish]);
 useEffect(()=>{if(toast){const t=setTimeout(()=>setToast(''),3500);return()=>clearTimeout(t)}},[toast]);
 useEffect(()=>{if(!data)return;if(route.startsWith('/product/')&&!data.products.some(p=>p.id===Number(route.split('/')[2]))&&extraProduct?.id!==Number(route.split('/')[2]))return;applySeo(route,extraProduct?{...data,products:[...data.products,extraProduct]}:data)},[route,data,extraProduct]);
 useEffect(()=>{if(!data||!route.startsWith('/product/'))return;const id=Number(route.split('/')[2]);if(data.products.some(p=>p.id===id))return;let active=true;api('products/'+id+'/').then(p=>{if(active)setExtraProduct(p)}).catch(()=>{if(active)setExtraProduct(null)});return()=>{active=false}},[route,data]);
 const ping=setToast;
 const add=(p,v,q=1)=>{if(!v||v.available<q)return ping('Choose an available size and colour.');setCart(old=>{const found=old.find(x=>x.variant_id===v.id);if(found&&(found.quantity+q)>v.available){ping('That is all the available stock in this size.');return old}return found?old.map(x=>x.variant_id===v.id?{...x,quantity:x.quantity+q}:x):[...old,{variant_id:v.id,product_id:p.id,name:p.name,code:p.code,colour:v.colour,size:v.size,price:p.sale_price||p.price,image:productPhotos(p)[0],quantity:q,available:v.available}]});ping('Added to your bag.')};
 const toggleWish=id=>setWish(w=>w.includes(id)?w.filter(x=>x!==id):[...w,id]);
 const whatsapp=(text='Hi Sasa Fits Line, I have a question.')=>data?.whatsapp?window.open('https://wa.me/'+data.whatsapp+'?text='+encodeURIComponent(text),'_blank','noopener'):ping('Shop WhatsApp is awaiting setup. No message has been sent.');
 if(loadError)return <div className="empty" role="alert"><h1>Shop unavailable</h1><p>{loadError}</p><button onClick={()=>location.reload()}>Try again <RefreshCw size={18}/></button></div>;
 if(!data)return <div className="loading"><p role="status">Loading the shop…</p></div>;
 if(route.startsWith('/staff'))return <Staff ping={ping} demo={isDemo()}/>;
 const count=cart.reduce((s,x)=>s+x.quantity,0);
 const shared={data,cart,setCart,wish,toggleWish,add,ping,whatsapp};
 let page;
 if(route.startsWith('/product/'))page=<Product key={route} id={Number(route.split('/')[2])} {...shared} data={extraProduct&&!data.products.some(p=>p.id===extraProduct.id)?{...data,products:[...data.products,extraProduct]}:data}/>;
 else if(route.startsWith('/shop'))page=<Shop key={route} initial={decodeURIComponent(route.split('/')[2]||'All')} search={search} {...shared}/>;
 else if(route==='/cart')page=<Cart {...shared}/>;
 else if(route==='/checkout')page=<Checkout {...shared}/>;
 else if(route.startsWith('/order/'))page=<Tracking number={route.split('/')[2]} {...shared}/>;
 else if(route==='/account')page=<Account {...shared}/>;
 else if(route.startsWith('/page/'))page=<Info name={route.split('/')[2]} {...shared}/>;
 else if(route==='/wishlist')page=<Shop initial="Saved" {...shared}/>;
 else if(route==='/')page=<Landing {...shared}/>;
 else page=<div className="empty"><h1>Page not found</h1><button onClick={()=>go('/shop')}>Back to shop <ArrowRight/></button></div>;
 return <><a className="skip-link" href="#main-content">Skip to content</a><div className="announcement store-announcement"><a href="/page/delivery">Same-day delivery within Nairobi</a></div><header><a className="wordmark" href="/" aria-label="SASA FITS LINE home"><img src="/assets/logo-v2-display.svg" alt="SASA FITS LINE"/></a><nav className={menu?'open':''}><a className={route.startsWith('/shop')?'active':''} href="/shop">Shop all</a><a href="/shop/New">New arrivals</a><a href="/shop/Tops">Clothing</a><a href="/shop/Accessories">Accessories</a><a href="/page/about">About</a></nav><div className="header-tools"><ThemeToggle/><button className="desktop-only" aria-label="Chat on WhatsApp" onClick={()=>whatsapp()}><MessageCircle size={21}/></button><button aria-label="Search" onClick={()=>setSearching(!searching)}><Search size={21}/></button><button className="desktop-only" aria-label="Saved fits" onClick={()=>go('/wishlist')}><Heart size={21}/></button><button aria-label={`Shopping bag, ${count} items`} onClick={()=>go('/cart')}><ShoppingBag size={21}/><span className="bag-count">{count}</span></button><button className="mobile-only" aria-label="Menu" onClick={()=>setMenu(!menu)}>{menu?<X/>:<Menu/>}</button></div></header>
 {searching&&<form className="searchbar" onSubmit={e=>{e.preventDefault();go('/shop');setSearching(false)}}><Search/><input autoFocus placeholder="Search products" value={search} onChange={e=>setSearch(e.target.value)}/><button type="submit">Search <ArrowRight size={18}/></button><button type="button" aria-label="Close search" onClick={()=>{setSearching(false);setSearch('')}}><X/></button></form>}
 <main id="main-content">{page}</main><footer><div className="footer-top"><div><img className="footer-brand" src="/assets/logo-v2-display-dark.svg" alt="SASA FITS LINE"/><p>Nairobi, Kenya</p></div><div><h4>Shop</h4><a href="/shop">Shop all</a><a href="/shop/New">New arrivals</a><a href="/wishlist">Saved items</a><a href="/account">Track your order</a></div><div><h4>Help</h4><a href="/page/delivery">Delivery & payment</a><a href="/page/returns">Returns & exchanges</a><a href="/page/sizing">Size guide</a><a href="/page/about">About us</a></div><div><h4>Contact</h4><button className="text-link" onClick={()=>whatsapp()}>WhatsApp us <ArrowUpRight size={16}/></button><a href="/page/contact">Contact & support</a>{data.instagram?.startsWith('https://') && <a href={data.instagram} target="_blank" rel="noopener noreferrer">Instagram</a>}{data.tiktok?.startsWith('https://') && <a href={data.tiktok} target="_blank" rel="noopener noreferrer">TikTok</a>}</div></div><div className="footer-bottom"><span>© {new Date().getFullYear()} SASA FITS LINE</span><div><a href="/page/privacy">Privacy</a><a href="/page/terms">Terms</a></div></div></footer><div className="mobile-nav">{[[Home,'Home','/'],[Search,'Shop','/shop'],[ShoppingBag,`Bag (${count})`,'/cart'],[User,'My orders','/account']].map(([Icon,label,path])=><button className={route===path?'selected':''} key={path} onClick={()=>go(path)}><Icon size={20}/><span>{label}</span></button>)}</div>{!route.startsWith('/product/')&&<button className={'whatsapp-float '+(route==='/checkout'?'checkout-float':'')} aria-label="Ask us on WhatsApp" onClick={()=>whatsapp()}><MessageCircle size={22}/><span>WhatsApp</span></button>}{toast&&<div role="status" className="toast"><CheckCircle2 size={18}/>{toast}</div>}</>;
}

function ProductCard({p,wish,toggleWish,showNew=true}){
  const photo = productPhotos(p)[0];
  const path = productPath(p);
  const saved = wish.includes(p.id);
  const newArrival = showNew && p.tags.includes('new');
  return <article className={'product-card' + (photo ? '' : ' product-card-text')}>
    {photo && <div className="product-image">
      <a href={path}><img src={photo} alt={p.name} loading="lazy"/></a>
    </div>}
    <div className="product-card-details">
      <div className="product-card-copy">
        <a className="product-name" href={path}>{p.name}</a>
        <p className="price">{money(p.sale_price || p.price)} {p.sale_price && <del>{money(p.price)}</del>}</p>
        {(newArrival || p.sale_price) && <p className="product-labels">
          {newArrival && <span>New</span>}{p.sale_price && <span>Sale</span>}
        </p>}
      </div>
      <button className="product-save" type="button" aria-label={saved ? 'Remove ' + p.name + ' from saved items' : 'Save ' + p.name}
        aria-pressed={saved} onClick={() => toggleWish(p.id)}><Heart size={18} fill={saved ? 'currentColor' : 'none'}/></button>
    </div>
  </article>;
}
function colour(c){return {Cream:'#e8dfcb',Black:'#262521',Rust:'#a64b2c',Indigo:'#344b68',Tan:'#b59369',White:'#faf9f5',Sand:'#b4a489',Olive:'#727761'}[c]||c}

function Landing(props){
  const {data} = props;
  const productsWithPhotos = data.products.filter(product => productPhotos(product).length);
  const featured = productsWithPhotos.find(product => product.tags.includes('featured')) || productsWithPhotos[0];
  const newArrivals = data.products.filter(product => product.tags.includes('new')).slice(0, 4);
  const categories = [...new Set(data.products.map(product => product.category))];
  return <>
    <section className={'hero store-hero' + (featured ? ' store-hero-photo' : '')}>
      <div className="hero-copy">
        <h1>Clothing &amp; accessories</h1>
        <p>A women-led shop based in Nairobi.</p>
        <a className="button" href="/shop">Shop all</a>
      </div>
      {featured && <figure className="store-feature">
        <a href={productPath(featured)}><img src={productPhotos(featured)[0]} alt={featured.name} fetchPriority="high"/></a>
        <figcaption><a href={productPath(featured)}>{featured.name}</a></figcaption>
      </figure>}
    </section>
    {categories.length > 0 && <section className="section store-categories">
      <h2>Shop by category</h2>
      <ul>{categories.map(name => <li key={name}><a href={'/shop/' + encodeURIComponent(name)}>{name}</a></li>)}</ul>
    </section>}
    {newArrivals.length > 0 && <section className="section store-arrivals">
      <div className="section-heading">
        <h2>New arrivals</h2>
        <a className="underline-link" href="/shop/New">View all new arrivals</a>
      </div>
      <div className="product-grid">{newArrivals.map(p => <ProductCard key={p.id} p={p} {...props} showNew={false}/>)}</div>
    </section>}
    <section className="section store-services" aria-label="Delivery, payment and exchanges">
      <a href="/page/delivery"><strong>Nairobi delivery</strong><span>See delivery areas and fees</span></a>
      <a href="/page/delivery"><strong>Payment options</strong><span>M-Pesa and pay on delivery</span></a>
      <a href="/page/returns"><strong>Returns &amp; exchanges</strong><span>How to get help with an order</span></a>
    </section>
  </>;
}
function Shop(props){const {data,initial='All',search=''}=props;const [category,setCategory]=useState(['New','Saved'].includes(initial)?'All':initial),[sort,setSort]=useState('new'),[size,setSize]=useState(''),[col,setCol]=useState(''),[max,setMax]=useState(''),[filters,setFilters]=useState(false);
 const categories = ['All', ...new Set([...data.products.map(product => product.category), ...(category === 'All' ? [] : [category])])];
 let products=data.products.filter(p=>(category==='All'||p.category===category)&&(!search||`${p.name} ${p.code} ${p.category} ${p.description}`.toLowerCase().includes(search.toLowerCase()))&&(!size||p.variants.some(v=>v.size===size&&v.available>0))&&(!col||p.variants.some(v=>v.colour===col&&v.available>0))&&(!max||(p.sale_price||p.price)<=Number(max))&&(initial!=='New'||p.tags.includes('new'))&&(initial!=='Saved'||props.wish.includes(p.id)));
 products.sort((a,b)=>sort==='low'?(a.sale_price||a.price)-(b.sale_price||b.price):sort==='high'?(b.sale_price||b.price)-(a.sale_price||a.price):b.id-a.id);
 return <section className="section shop-page"><div className="breadcrumbs"><a href="/">Home</a> / The shop</div><div className="section-heading"><div><h1>{initial==='Saved'?'Saved items':initial==='New'?'New arrivals':category==='All'?'Shop all':category}</h1></div><span className="eyebrow">{products.length} {products.length === 1 ? 'item' : 'items'}</span></div><div className="shop-toolbar"><div className="category-tabs">{categories.map(c=><button className={c===category?'active':''} key={c} onClick={()=>setCategory(c)}>{c}</button>)}</div><button className="filter-btn" onClick={()=>setFilters(!filters)}><SlidersHorizontal size={16}/> Filters</button><select aria-label="Sort products" value={sort} onChange={e=>setSort(e.target.value)}><option value="new">Latest first</option><option value="low">Price: low to high</option><option value="high">Price: high to low</option></select></div>{filters&&<div className="filter-panel"><label>Size<select value={size} onChange={e=>setSize(e.target.value)}><option value="">All sizes</option>{[...new Set(data.products.flatMap(p=>p.variants.map(v=>v.size)))].map(s=><option key={s}>{s}</option>)}</select></label><label>Colour<select value={col} onChange={e=>setCol(e.target.value)}><option value="">All colours</option>{[...new Set(data.products.flatMap(p=>p.variants.map(v=>v.colour)))].map(s=><option key={s}>{s}</option>)}</select></label><label>Maximum price (KES)<input type="number" min="0" value={max} onChange={e=>setMax(e.target.value)} placeholder="Any price"/></label><button onClick={()=>setFilters(false)}>Apply filters <Check size={16}/></button><button className="secondary" onClick={()=>{setSize('');setCol('');setMax('')}}>Reset</button></div>}{search&&<p>Results for “{search}”</p>}<div className="product-grid">{products.map(p=><ProductCard key={p.id} p={p} {...props}/>)}</div>{!products.length&&<div className="empty"><Search/><h2>No products found</h2><p>Try another category or clear your filters.</p><button onClick={()=>{setCategory('All');setSize('');setCol('');setMax('')}}>Clear filters</button></div>}</section>
}
function Product({id,...props}){const p=props.data.products.find(x=>x.id===id);const [col,setCol]=useState(p?.variants[0]?.colour),[size,setSize]=useState(''),[img,setImg]=useState(0),[guide,setGuide]=useState(false),[alertPhone,setAlertPhone]=useState('');useEffect(()=>{if(p){const recent=saved('recent',[]);save('recent',[p.id,...recent.filter(x=>x!==p.id)].slice(0,8))}},[id]);if(!p)return <div className="empty"><h1>Product not found</h1><a href="/shop">Back to shop</a></div>;
 const photos=productPhotos(p);
 const colours=[...new Set(p.variants.map(v=>v.colour))],sizes=[...new Set(p.variants.map(v=>v.size))],variant=p.variants.find(v=>v.colour===col&&v.size===size);
 return <><div className="section product-page"><div className="breadcrumbs"><a href="/shop">The shop</a> / {p.category} / {p.name}</div><div className={photos.length ? "product-detail" : "product-detail product-without-photo"}>{photos.length > 0 && <div className="gallery"><img className="main-product" src={photos[img] || photos[0]} alt={p.name}/>{photos.length > 1 && <div className="thumbs">{photos.map((photo,i)=><button type="button" onClick={()=>setImg(i)} key={photo}><img src={photo} alt={'View photo '+(i+1)}/></button>)}</div>}</div>}<div className="product-info"><div className="eyebrow">{p.category.toUpperCase()} / {p.code}</div><h1>{p.name}</h1><p className="detail-price">{money(p.sale_price||p.price)} {p.sale_price&&<del>{money(p.price)}</del>}</p><p className="description">{p.description}</p><div className="choice-label">COLOUR: <strong>{col}</strong></div><div className="colour-options">{colours.map(c=><button className={c===col?'selected':''} onClick={()=>{setCol(c);setSize('')}} key={c}><i style={{background:colour(c)}}/>{c}</button>)}</div><div className="choice-label">CHOOSE YOUR SIZE <button className="text-link" onClick={()=>setGuide(!guide)}>Size guide <ArrowUpRight size={14}/></button></div><div className="size-options">{sizes.map(s=>{const v=p.variants.find(x=>x.colour===col&&x.size===s);return <button disabled={!v?.available} className={size===s?'selected':''} onClick={()=>setSize(s)} key={s}>{s}{!v?.available&&<span>Imeisha</span>}</button>})}</div>{variant&&<p className="stock-note"><span className="tiny-dot"/>{variant.available<=3?`Only ${variant.available} left`:'In stock'}</p>}<div className="mobile-buy-actions"><div className="add-bar"><button className="add-main" onClick={()=>props.add(p,variant)}>Add to bag <ShoppingBag size={20}/></button><button className="secondary" aria-label="Save this product" onClick={()=>props.toggleWish(p.id)}><Heart fill={props.wish.includes(p.id)?'currentColor':'none'}/></button></div><button className="whatsapp-order" onClick={()=>props.whatsapp(`Hi, I’d like ${p.code} ${p.name}, ${col}, size ${size||'(help me choose)'}.`)}>Order on WhatsApp <ArrowUpRight size={17}/></button></div><div className="product-perks"><p><Truck size={18}/> Same-day delivery within Nairobi. Fee shown at checkout.</p><p><ShieldCheck size={18}/> M-Pesa or pay on delivery with delivery fee upfront.</p><a href="/page/returns"><RefreshCw size={18}/> Exchange information <ArrowUpRight size={13}/></a></div><details><summary>Care & fit <Plus size={16}/></summary><p>Check the garment label for care instructions. Measurements shown in the guide are provisional until the shop measures its actual stock.</p></details><details><summary>Need a size that’s sold out? <Plus size={16}/></summary><p>Choose a colour and enter your phone. We’ll notify you when the first sold-out size returns.</p><form onSubmit={async e=>{e.preventDefault();try{if(isDemo())throw Error('Stock alerts need the connected shop server.');const v=p.variants.find(v=>v.colour===col&&v.available===0);if(!v)throw Error('This colour has no sold-out sizes.');await api('stock-alerts/',{method:'POST',body:{variant_id:v.id,phone:alertPhone}});props.ping('You’re on the restock list.')}catch(e){props.ping(e.message)}}}><input aria-label="Phone for restock alert" inputMode="tel" required placeholder="0712 345 678" value={alertPhone} onChange={e=>setAlertPhone(e.target.value)}/><button>Notify me</button></form></details></div></div>{guide&&<div className="modal-backdrop" onClick={()=>setGuide(false)}><div className="modal" onClick={e=>e.stopPropagation()}><button className="modal-close" aria-label="Close guide" onClick={()=>setGuide(false)}><X/></button><h2>Size guide</h2><SizeGuide/></div></div>}<div className="section-heading related-heading"><h2>More products</h2><a href="/shop">Shop all <ArrowUpRight size={17}/></a></div><div className="product-grid">{props.data.products.filter(x=>x.id!==p.id).slice(0,4).map(x=><ProductCard p={x} key={x.id} {...props}/>)}</div></div></>;
}
function Cart(props){const {cart,setCart}=props,total=cart.reduce((s,x)=>s+x.price*x.quantity,0);return <section className="section"><h1>Your bag <small>({cart.reduce((s,x)=>s+x.quantity,0)})</small></h1>{!cart.length?<div className="empty"><ShoppingBag size={40}/><h2>Your bag is empty</h2><a className="button" href="/shop">Shop all</a></div>:<div className="cart-layout"><div>{cart.map(x=><div className="cart-item" key={x.variant_id}>{isProductPhoto(x.image) && <img src={x.image} alt=""/>}<div><span className="eyebrow">{x.code}</span><h3>{x.name}</h3><p>{x.colour} / {x.size}</p><div className="quantity"><button aria-label={'Decrease '+x.name} onClick={()=>setCart(c=>c.map(a=>a.variant_id===x.variant_id?{...a,quantity:Math.max(1,a.quantity-1)}:a))}><Minus size={14}/></button><span>{x.quantity}</span><button aria-label={'Increase '+x.name} onClick={()=>setCart(c=>c.map(a=>a.variant_id===x.variant_id?{...a,quantity:Math.min(a.available,a.quantity+1)}:a))}><Plus size={14}/></button></div></div><div className="cart-item-right"><strong>{money(x.price*x.quantity)}</strong><button className="text-link" onClick={()=>setCart(c=>c.filter(a=>a.variant_id!==x.variant_id))}>Remove</button></div></div>)}<a className="underline-link" href="/shop"><ArrowLeft size={17}/> Continue shopping</a></div><aside className="summary"><h2>Order summary</h2><div><span>Items subtotal</span><strong>{money(total)}</strong></div><div><span>Delivery</span><span>Calculated at checkout</span></div><p className="summary-note">Same-day delivery within Nairobi. Choose your area at checkout to see the fee.</p><a href="/checkout" className="button">Checkout <ArrowRight size={18}/></a><p className="secure"><ShieldCheck size={15}/> M-Pesa accepted · Guest checkout</p></aside></div>}</section>}
function DeliveryAddress({locations, area, landmark, prefix = '', change}) {
  const [query, setQuery] = useState('');
  const locationName = prefix + 'location_id';
  const landmarkName = prefix + 'landmark';
  const matching = locations.filter(location =>
    location.id === Number(area) ||
    location.name.toLowerCase().includes(query.trim().toLowerCase())
  );
  return <>
    <label>
      {prefix ? 'Search recipient delivery areas' : 'Search delivery areas'}
      <input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="Enter a Nairobi area"/>
    </label>
    <label>
      {prefix ? 'Recipient delivery location' : 'Delivery location'}
      <select required name={locationName} value={area || ''} onChange={change}>
        <option value="">Choose your Nairobi area</option>
        {matching.map(location => <option key={location.id} value={location.id}>{location.name} · {money(location.fee)}</option>)}
      </select>
    </label>
    {matching.length === 0 && <p className="muted" role="status">No delivery areas match your search.</p>}
    <label>
      {prefix ? 'Recipient street, building or landmark' : 'Street, building or landmark'}
      <input required name={landmarkName} value={landmark || ''} onChange={change}
        maxLength={300} autoComplete={prefix ? 'shipping street-address' : 'billing street-address'}
        placeholder="Building name, floor or nearest landmark"/>
    </label>
  </>;
}

function CheckoutPhoneVerification({phone, verified, onVerify, ping}) {
  const [code, setCode] = useState('');
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function requestCode() {
    setError('');
    setBusy(true);
    try {
      const result = await api('auth/request-code/', {method: 'POST', body: {phone}});
      setCode('');
      setSent(true);
      ping(result.test_code ? 'Test code: ' + result.test_code : result.message);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function verifyCode() {
    setError('');
    setBusy(true);
    try {
      await api('auth/verify-code/', {method: 'POST', body: {phone, code}});
      onVerify(phone);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return <section className="form-section">
    <h3>Verify your phone</h3>
    {verified ? <p role="status">Phone verified.</p> : <>
      <p className="muted">Enter the SMS code sent to your contact number.</p>
      {sent && <div className="inline-form">
        <input aria-label="SMS code" inputMode="numeric" autoComplete="one-time-code"
          maxLength={6} value={code} onChange={e => setCode(e.target.value)} placeholder="6-digit code"/>
        <button type="button" disabled={busy || !/^\d{6}$/.test(code)} onClick={verifyCode}>Verify</button>
      </div>}
      <button type="button" className="secondary" disabled={busy || !phone} onClick={requestCode}>
        {sent ? 'Resend code' : 'Send verification code'}
      </button>
    </>}
    {error && <p className="error" role="alert">{error}</p>}
  </section>;
}

function Checkout({cart, data, ping, whatsapp}) {
  const [form, setForm] = useState(() => ({...saved('details', {}), payment_method: 'mpesa'}));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [other, setOther] = useState(false);
  const [different, setDifferent] = useState(false);
  const [verifiedPhone, setVerifiedPhone] = useState('');
  const demo = isDemo();
  const verified = Boolean(form.phone && verifiedPhone === form.phone);
  const subtotal = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  const billingArea = data.locations.find(location => location.id === Number(form.location_id));
  const deliveryArea = different
    ? data.locations.find(location => location.id === Number(form.shipping_location_id))
    : billingArea;
  const fee = deliveryArea?.fee ?? 0;

  function change(e) {
    const {name, value} = e.target;
    setForm(previous => ({...previous, [name]: value}));
    if (name === 'phone') setVerifiedPhone('');
  }

  const field = (name, label, attrs = {}) => <label>
    {label}<input required name={name} value={form[name] || ''} onChange={change} {...attrs}/>
  </label>;

  async function submit(e) {
    e.preventDefault();
    if (busy || (!demo && !verified)) return;
    if (!billingArea || !deliveryArea) {
      setError('Choose an available Nairobi area for each address.');
      return;
    }
    setError('');
    setBusy(true);

    const details = {
      name: form.name,
      phone: form.phone,
      location_id: deliveryArea.id,
      landmark: different ? form.shipping_landmark : form.landmark,
      recipient_name: different ? form.recipient_name : '',
      recipient_phone: different ? form.recipient_phone : '',
      mpesa_phone: other ? form.mpesa_phone : '',
      payment_method: form.payment_method,
      email: form.email,
      notes: form.notes,
    };

    try {
      save('details', {
        name: form.name, phone: form.phone, location_id: billingArea.id, landmark: form.landmark,
      });
      let result;
      if (demo) {
        const now = Date.now();
        const cod = form.payment_method === 'cod';
        result = {
          order: {
            ...details, number: 'DEMO-' + now.toString(36).toUpperCase(), items: cart,
            subtotal, discount: 0, delivery_fee: fee, total: subtotal + fee,
            due_now: cod ? fee : subtotal + fee, amount_paid: 0,
            status: cod ? 'awaiting_delivery_fee' : 'pending_payment',
            created_at: new Date(now).toISOString(),
            expires_at: new Date(now + 900000).toISOString(),
            location: deliveryArea.name, demo: true,
          },
          token: 'local-preview',
        };
      } else {
        const items = cart.map(({variant_id, quantity}) => ({variant_id, quantity}));
        result = await api('checkout/', {method: 'POST', body: {...details, items}});
      }
      const orders = saved('orders', {});
      orders[result.order.number] = result;
      save('orders', orders);
      go('/order/' + result.order.number);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  if (!demo && data.checkout_enabled === false) return <section className="section empty">
    <h1>Ordering is currently closed</h1>
    <p>Checkout will open when products, delivery and payments are ready.</p>
    <a className="button" href="/shop">Browse the shop</a>
  </section>;

  return <section className="section checkout-page">
    <a className="breadcrumbs" href="/cart"><ArrowLeft size={14}/> Back to your bag</a>
    <h1>Checkout</h1>
    {!cart.length ? <div className="empty">
      <h2>Your bag is empty</h2><a className="button" href="/shop">Shop all</a>
    </div> : <form onSubmit={submit} className="checkout-layout">
      <div>
        <section className="form-section">
          <h3>Your details</h3>
          <p className="muted">Guest checkout. Your details are saved in this browser for next time.</p>
          <div className="form-grid">
            {field('name', 'Full name', {autoComplete: 'name', maxLength: 150})}
            {field('phone', 'Phone number', {autoComplete: 'tel', type: 'tel', placeholder: '0712 345 678'})}
            <DeliveryAddress locations={data.locations} area={form.location_id} landmark={form.landmark} change={change}/>
          </div>
          <p className="location-note"><MapPin size={15}/> Same-day delivery within Nairobi only.</p>
          <button type="button" className="text-link" onClick={() => whatsapp('Hi, my delivery area isn’t listed. Can you help?')}>My area isn’t listed</button>
        </section>
        <section className="form-section">
          <label className="checkbox">
            <input type="checkbox" checked={different} onChange={e => setDifferent(e.target.checked)}/>
            Deliver to a different address
          </label>
          {different && <div className="form-grid">
            {field('recipient_name', 'Recipient name', {autoComplete: 'shipping name', maxLength: 150})}
            {field('recipient_phone', 'Recipient phone', {autoComplete: 'shipping tel', type: 'tel'})}
            <DeliveryAddress locations={data.locations} area={form.shipping_location_id}
              landmark={form.shipping_landmark} prefix="shipping_" change={change}/>
          </div>}
          <details>
            <summary>Add email or a note for the rider (optional) <Plus size={15}/></summary>
            <label>Email<input type="email" name="email" value={form.email || ''} onChange={change} autoComplete="email"/></label>
            <label>Order note<textarea name="notes" maxLength={1000} value={form.notes || ''} onChange={change} placeholder="Call before arriving, for example"/></label>
          </details>
        </section>
        {!demo && <CheckoutPhoneVerification key={form.phone || ''} phone={form.phone}
          verified={verified} onVerify={setVerifiedPhone} ping={ping}/>}
        <section className="form-section">
          <h3>Your payment</h3>
          <label className={'payment-option ' + (form.payment_method === 'mpesa' ? 'selected' : '')}>
            <input type="radio" name="payment_method" value="mpesa" checked={form.payment_method === 'mpesa'} onChange={change}/>
            <span><strong>Pay now with M-Pesa</strong><small>Pay for items and delivery together.</small></span>
            <span className="mpesa">M-PESA</span>
          </label>
          <label className={'payment-option ' + (form.payment_method === 'cod' ? 'selected' : '')}>
            <input type="radio" name="payment_method" value="cod" checked={form.payment_method === 'cod'} onChange={change}/>
            <span><strong>Pay on delivery</strong><small>Pay {deliveryArea ? money(fee) : 'the delivery fee'} now. Pay for your items at the door.</small></span>
            <Truck size={24}/>
          </label>
          <button type="button" className="text-link" aria-expanded={other} onClick={() => setOther(!other)}>
            Use a different M-Pesa number <ChevronDown size={13}/>
          </button>
          {other && field('mpesa_phone', 'M-Pesa phone number', {type: 'tel', placeholder: '0712 345 678'})}
          <p className="muted">Enter your PIN only on the M-Pesa prompt sent to your phone.</p>
        </section>
      </div>
      <aside className="summary">
        <h2>Order summary</h2>
        <details open>
          <summary>{cart.length} selected fits <ChevronDown size={15}/></summary>
          {cart.map(item => <div className="mini-item" key={item.variant_id}>
            {isProductPhoto(item.image) && <img src={item.image} alt=""/>}
            <span>{item.name}<small>{item.colour} / {item.size} × {item.quantity}</small></span>
            <strong>{money(item.price * item.quantity)}</strong>
          </div>)}
        </details>
        <div><span>Subtotal</span><strong>{money(subtotal)}</strong></div>
        <div><span>Delivery {deliveryArea && '/ ' + deliveryArea.name}</span><strong>{deliveryArea ? money(fee) : 'Select area'}</strong></div>
        <div className="summary-total"><span>Total</span><strong>{money(subtotal + fee)}</strong></div>
        {form.payment_method === 'cod' && <div className="due-now">
          <span>Pay now (delivery)</span><strong>{deliveryArea ? money(fee) : 'Select area'}</strong>
          <small>At the door: {money(subtotal)}</small>
        </div>}
        {error && <p role="alert" className="error"><AlertCircle size={17}/>{error}</p>}
        <p className="delivery-rule"><strong>Delivery fee is non-refundable.</strong> This includes refused delivery, an unreachable recipient or cancellation after dispatch.</p>
        <p className="muted">By ordering, you agree to the <a href="/page/terms">terms</a> and <a href="/page/returns">exchange information</a>.</p>
        <button disabled={busy || (!demo && !verified)} className="place-order" type="submit">
          {busy ? 'Placing order…' : demo ? 'Place test order' : 'Place order'} <ArrowRight size={18}/>
        </button>
        <p className="secure"><ShieldCheck size={15}/>{demo ? 'Preview only. No real payment.' : 'Secure M-Pesa payment'}</p>
      </aside>
    </form>}
  </section>;
}
function Tracking({number,...props}){const [entry,setEntry]=useState(saved('orders',{})[number]),[busy,setBusy]=useState(false),[message,setMessage]=useState(''),[prompt,setPrompt]=useState(false);const order=entry?.order,headers={'X-Order-Token':entry?.token||''};
 async function refresh(){if(!entry||order.demo)return;try{const o=await api('orders/'+number+'/',{headers});setEntry({...entry,order:o});const all=saved('orders',{});all[number]={...entry,order:o};save('orders',all)}catch(e){setMessage(e.message)}}
 useEffect(()=>{refresh();if(!order?.demo){const t=setInterval(refresh,10000);return()=>clearInterval(t)}},[number]);
 if(!order)return <section className="section empty"><Package size={40}/><h1>Find your order</h1><p>Use the phone you ordered with to look it up securely.</p><a className="button" href="/account">Look up an order</a></section>;
 const confirmed=['confirmed','dispatched','on_the_way','delivered','returned'].includes(order.status),due=Math.max(0,order.total-order.amount_paid);
 async function pay(){setBusy(true);try{if(!order.demo){const p=await api(`orders/${number}/pay/`,{method:'POST',headers,body:{}});if(p.status==='failed')throw Error('Prompt failed. Check payment status before retrying.');setMessage(p.message)}else setMessage('This is a preview. No STK prompt was sent and no money will move.');setPrompt(true)}catch(e){setMessage(e.message)}finally{setBusy(false)}}
 async function testPayment(){setBusy(true);try{let updated;if(order.demo)updated={...order,status:'confirmed',amount_paid:order.due_now};else updated=await api(`orders/${number}/test-pay/`,{method:'POST',headers,body:{}});const next={...entry,order:updated};setEntry(next);const all=saved('orders',{});all[number]=next;save('orders',all);props.setCart([]);setMessage('Test payment confirmed. No real money moved.')}catch(e){setMessage(e.message)}finally{setBusy(false)}}
 return <section className="section tracking"><h1>Order details</h1><p className="order-number">ORDER {number} <span className={'status '+(confirmed?'paid':'')}>{statusText(order.status)}</span></p><div className="tracking-grid"><div><div className="timeline">{['Received','Confirmed','Dispatched','Delivered'].map((s,i)=>{let step=order.status==='delivered'?3:['dispatched','on_the_way'].includes(order.status)?2:confirmed?1:0;return <div className={i<=step?'complete':''} key={s}><span>{i<=step?<Check size={16}/>:i+1}</span><strong>{s}</strong></div>})}</div>{!confirmed&&!['expired','cancelled'].includes(order.status)&&<div className="payment-screen"><ShieldCheck size={32}/><h2>{order.payment_method==='cod'?'Pay your delivery fee':'Pay with M-Pesa'}</h2><p>{order.payment_method==='cod'?`Pay ${money(order.delivery_fee)} to confirm your order. ${money(order.subtotal-order.discount)} is collected at the door.`:`Pay ${money(order.total)} using M-Pesa to confirm your order.`}</p><p className="muted">Reservation expires at {new Date(order.expires_at).toLocaleTimeString('en-KE',{hour:'2-digit',minute:'2-digit'})}. No PIN is entered here.</p><button disabled={busy} onClick={pay}>{busy?'Please wait…':prompt?'Retry M-Pesa prompt':'Send M-Pesa prompt'} <Phone size={18}/></button>{prompt&&<p>Check your phone to enter your PIN.</p>}{prompt&&(order.demo||props.data.payment_mode==='test')&&<button className="secondary" disabled={busy} onClick={testPayment}>Simulate successful test payment</button>}<button className="text-link" onClick={()=>{refresh();setMessage('Payment status refreshed. Confirmation can take a moment.')}}>Check payment status <RefreshCw size={14}/></button></div>}{message&&<p role="status" className="notice">{message}</p>}<div className="delivery-details"><h3>Delivery address</h3><p className="muted">Delivery fee is non-refundable. This includes refused delivery, an unreachable recipient and cancellation after dispatch.</p><p>{order.recipient_name||order.name}<br/>{order.landmark}<br/>{order.location}, Nairobi<br/>{order.recipient_phone||order.phone}</p>{order.notes&&<p>Rider note: {order.notes}</p>}<button className="text-link" onClick={()=>props.whatsapp(`Hi, I need help with order ${number}.`)}>Get help with this order <ArrowUpRight size={15}/></button></div></div><aside className="summary"><h3>YOUR ORDER</h3>{order.items.map((x,i)=><div key={i}><span>{x.name}<small>{x.colour} / {x.size} × {x.quantity}</small></span><strong>{money(x.price*x.quantity)}</strong></div>)}<div><span>Delivery</span><strong>{money(order.delivery_fee)}</strong></div><div className="summary-total"><span>Total</span><strong>{money(order.total)}</strong></div><div><span>Paid</span><strong>{money(order.amount_paid)}</strong></div><div><span>Balance</span><strong>{money(due)}</strong></div><button className="secondary" onClick={()=>window.print()}>Print order summary</button></aside></div></section>
}
function Account(props){const [form,setForm]=useState({phone:'',code:'',number:''}),[stage,setStage]=useState(0),[error,setError]=useState(''),[orders,setOrders]=useState(Object.values(saved('orders',{})));async function verify(){try{if(isDemo())throw Error('Order lookup by SMS requires the connected Django server. Your orders from this browser appear below.');if(stage===0){const r=await api('auth/request-code/',{method:'POST',body:{phone:form.phone}});setStage(1);props.ping(r.test_code?`Test code: ${r.test_code}`:r.message)}else{await api('auth/verify-code/',{method:'POST',body:form});const r=await api('orders/lookup/',{method:'POST',body:form});const savedOrders=saved('orders',{});r.forEach(x=>savedOrders[x.order.number]=x);save('orders',savedOrders);setOrders(r);setStage(2)}}catch(e){setError(e.message)}}return <section className="section account-page"><h1>Your orders</h1><div className="account-layout"><div><h2>Find an order</h2><p>We’ll send a code to the phone number used for your order.</p><form onSubmit={e=>{e.preventDefault();verify()}}><label>Phone number<input required inputMode="tel" autoComplete="tel" placeholder="0712 345 678" value={form.phone} onChange={e=>setForm({...form,phone:e.target.value})}/></label>{stage>0&&<label>SMS code<input required inputMode="numeric" autoComplete="one-time-code" value={form.code} onChange={e=>setForm({...form,code:e.target.value})}/></label>}<label>Order number (optional)<input value={form.number} onChange={e=>setForm({...form,number:e.target.value})}/></label><button>{stage===0?'Send my code':'Verify & find orders'} <ArrowRight size={18}/></button>{error&&<p className="error">{error}</p>}</form></div><div><h2>Your recent orders</h2>{orders.length?orders.map(({order:o})=><a className="order-row" href={'/order/'+o.number} key={o.number}><Package/><span><strong>{o.number}</strong><small>{statusText(o.status)} · {money(o.total)}</small></span><ArrowUpRight/></a>):<p className="muted">No orders saved in this browser yet.</p>}<a className="underline-link" href="/wishlist">Saved items ({props.wish.length}) <Heart size={16}/></a><h3 className="recent-title">Recently viewed</h3><div className="recent-products">{saved('recent',[]).map(id=>props.data.products.find(p=>p.id===id)).filter(Boolean).slice(0,4).map(p=><a key={p.id} href={productPath(p)}>{productPhotos(p)[0] && <img src={productPhotos(p)[0]} alt=""/>}<span>{p.name}</span></a>)}</div></div></div></section>}
function SizeGuide(){return <><p>Illustrative garment measurements in cm. Confirm the actual item with the shop before ordering.</p><div className="table-wrap"><table><thead><tr><th>Size</th><th>Chest</th><th>Length</th><th>Shoulder</th></tr></thead><tbody>{[['S',100,68,44],['M',106,71,47],['L',112,74,50],['XL',118,77,53]].map(row=><tr key={row[0]}>{row.map((x,i)=><td key={i}>{x}</td>)}</tr>)}</tbody></table></div><p className="muted">Measure a favourite tee flat. Double the chest width. Denim sizes are waist inches; shoes use EU sizing.</p></>}
function Info({name,data,whatsapp}){const title={about:'About Sasa Fits Line',delivery:'Delivery & payment',returns:'Returns & exchanges',sizing:'Size guide',privacy:'Privacy',terms:'Shop terms',contact:'Contact'}[name]||'Shop information';return <section className="section info-page"><a className="breadcrumbs" href="/">Home</a><h1>{title}</h1>{name==='about'?<><p>Sasa Fits Line is a women-led clothing and accessories shop based in Nairobi, Kenya.</p><p>We deliver the same day within Nairobi. Choose your area at checkout to see the delivery fee.</p><a className="button" href="/shop">Shop all <ArrowUpRight/></a></>:name==='delivery'?<><h2>Same-day delivery within Nairobi.</h2><p>All deliveries are made on the same day. Choose your Nairobi area at checkout to see the delivery fee.</p>{isDemo()&&<p className="notice">These are sample rates for preview. The shop must confirm its delivery areas and fees before launch.</p>}<div className="table-wrap"><table><thead><tr><th>Area</th><th>Delivery fee</th><th>Delivery time</th></tr></thead><tbody>{data.locations.map(l=><tr key={l.id}><td>{l.name}</td><td>{money(l.fee)}</td><td>{l.eta}</td></tr>)}</tbody></table></div><h2>Payment options</h2><p>Pay the full total by M-Pesa, or pay the delivery fee first and the items balance at the door. Orders are confirmed only after payment verification.</p><p>Live M-Pesa will send a prompt to your phone. Enter your PIN on your phone’s M-Pesa prompt only.</p><button onClick={()=>whatsapp('Hi, can you help with my delivery area?')}>Ask about your area <ArrowUpRight/></button></>:name==='sizing'?<SizeGuide/>:name==='returns'?<><p>Contact the shop with your order number before returning or exchanging an item. Keep the item unworn, with its labels and packaging.</p><p className="notice">The delivery fee is non-refundable, including refused delivery, an unreachable recipient or cancellation after dispatch. The item exchange window and return charges are awaiting the shop’s approval. This preview does not promise a refund or exchange period.</p><button onClick={()=>whatsapp('Hi, I’d like help with an exchange. My order number is…')}>Talk about an exchange <ArrowUpRight/></button></>:name==='privacy'?<><p>Checkout collects your name, phone number, delivery area and landmark so the shop can process payment and deliver your order. Optional email and order notes are used for customer support.</p><p>Selected delivery staff receive the contact and address details needed for their assigned delivery. M-Pesa payment processing is handled by Safaricom. The site never asks for your M-Pesa PIN.</p><p>Cart, wishlist and recent order links are stored in this browser. Clearing browser data removes these saved details. Treat order links as private.</p><p className="notice">The final controller contact, retention periods, service providers and rights-request process must be approved before customer data is collected in production.</p></>:name==='terms'?<><h2>Before you order</h2><p>Prices are in Kenyan shillings. Delivery is currently limited to listed Nairobi areas. Product availability is checked on the server when an order is placed.</p><p>An unpaid reservation lasts 15 minutes. An order is confirmed only when the full payment or pay-on-delivery fee is verified. Delivery fee changes do not affect an existing order.</p><p className="notice">The delivery fee is non-refundable. It covers the delivery trip even if delivery is refused, the recipient is unreachable or an order is cancelled after dispatch. The shop still needs to approve payment-at-door methods and tax details. Preview orders are tests and do not create a sale.</p></>:<><p>Contact us for sizing, delivery or help with an order.</p>{data.whatsapp?<button onClick={()=>whatsapp()}>Message the shop <ArrowUpRight/></button>:<p className="notice">Shop phone and WhatsApp details are awaiting setup.</p>}{data.email&&<p><a href={'mailto:'+data.email}>{data.email}</a></p>}<p>Nairobi, Kenya. Collection address and operating hours will be added when confirmed.</p><a className="underline-link" href="/account">Track an existing order <ArrowUpRight size={16}/></a></>}</section>}
function Staff({ping,demo}){const [session,setSession]=useState(null),[form,setForm]=useState({username:'',password:'',otp:''}),[error,setError]=useState(''),[data,setData]=useState(null),[tab,setTab]=useState('Orders'),[busy,setBusy]=useState(false),[localToast,setLocalToast]=useState('');const say=t=>{setLocalToast(t);setTimeout(()=>setLocalToast(''),4000)};
 async function load(){try{const d=await api('staff/data/');setData(d)}catch(e){setError(e.message)}}
 useEffect(()=>{if(!demo)api('staff/session/').then(s=>{setSession(s);if(s.authenticated)load()}).catch(e=>setError(e.message))},[]);
 async function action(path,body){setBusy(true);try{await api('staff/'+path,{method:'POST',body});say('Saved.');load()}catch(e){setError(e.message)}finally{setBusy(false)}}
 if(!session?.authenticated)return <div className="staff-login"><div className="staff-theme"><ThemeToggle/></div><img className="login-brand" src="/assets/logo-v2-display.svg" alt="SASA FITS LINE"/><h1>Staff<br/>Sign in.</h1><p>Authorised team members only.</p>{demo?<p className="notice">Staff operations require the Django server. The hosted storefront preview has no staff accounts or customer database.</p>:<form onSubmit={async e=>{e.preventDefault();try{const s=await api('staff/session/',{method:'POST',body:form});setSession(s);load()}catch(e){setError(e.message)}}}>{[['username','Username','text'],['password','Password','password'],['otp','Authenticator code (super admin)','text']].map(([k,l,t])=><label key={k}>{l}<input type={t} required={k!=='otp'} value={form[k]} onChange={e=>setForm({...form,[k]:e.target.value})} autoComplete={k==='password'?'current-password':k==='username'?'username':'one-time-code'}/></label>)}<button>Sign in <ArrowRight size={18}/></button></form>}{error&&<p className="error">{error}</p>}</div>;
 const role=session.role;const tabs=['Orders',...(data?.products?['Products']:[]),...(data?.payments?['Payments']:[]),...(data?.locations?['Delivery areas']:[]),...(data?.report?['Reports']:[]),...(data?.activity?['Activity','Staff','Refunds']:[])];
 return <div className="staff-app"><div className="staff-theme"><ThemeToggle/></div><aside className="staff-sidebar"><img className="staff-brand" src="/assets/logo-v2-display-dark.svg" alt="SASA FITS LINE"/><span className="eyebrow">CONTROL ROOM</span><nav>{tabs.map(t=><button className={tab===t?'selected':''} onClick={()=>setTab(t)} key={t}>{t}</button>)}</nav><p>{session.username}<small>{role.toUpperCase()}</small></p><button className="text-link" onClick={async()=>{await api('staff/session/',{method:'DELETE'});setSession(null)}}><LogOut size={16}/> Sign out</button></aside><main className="staff-content"><div className="section-heading"><div><div className="eyebrow">OPERATIONS / {role.toUpperCase()}</div><h1>{tab}</h1></div><button className="secondary" onClick={load}><RefreshCw size={16}/> Refresh</button></div>{error&&<p className="error" role="alert" onClick={()=>setError('')}>{error} <X size={14}/></p>}{localToast&&<p className="notice">{localToast}</p>}{!data?<p>Loading operations…</p>:<><div className="stats"><div><span>Orders loaded</span><strong>{data.orders.length}</strong></div><div><span>Awaiting payment</span><strong>{data.orders.filter(o=>['pending_payment','awaiting_delivery_fee'].includes(o.status)).length}</strong></div><div><span>Ready to dispatch</span><strong>{data.orders.filter(o=>o.status==='confirmed').length}</strong></div><div><span>{data.report?'Collected':'Your role'}</span><strong>{data.report?money(data.report.collected):role}</strong></div></div>{tab==='Orders'&&<StaffOrders data={data} role={role} action={action} busy={busy}/>}{tab==='Products'&&<StaffProducts products={data.products} action={action}/>} {tab==='Delivery areas'&&<><p className="muted">Changing a fee affects new orders only. Pause an area when riders cannot reach it.</p><div className="staff-cards">{data.locations.map(l=><form className="panel" key={l.id} onSubmit={e=>{e.preventDefault();const f=new FormData(e.target);action('locations/',{id:l.id,name:l.name,fee:Number(f.get('fee')),active:f.get('active')==='on'})}}><h3>{l.name}</h3><label>Fee (KES)<input name="fee" type="number" min="0" defaultValue={l.fee} required/></label><p className="muted">Same-day delivery</p><label className="checkbox"><input name="active" type="checkbox" defaultChecked={l.active}/> Active</label><button>Save area</button></form>)}</div><form className="panel" onSubmit={e=>{e.preventDefault();const f=new FormData(e.target);action('locations/',{name:f.get('name'),fee:Number(f.get('fee')),active:true})}}><h3>Add delivery area</h3><label>Name<input name="name" required/></label><label>Fee (KES)<input type="number" min="0" name="fee" required/></label><button>Add area</button></form></>}{tab==='Payments'&&<><div className="table-wrap"><table><thead><tr><th>Order</th><th>Receipt</th><th>Amount</th><th>Status</th><th>Details</th></tr></thead><tbody>{data.payments.map(p=><tr key={p.id}><td>{p.order__number}<small>ID {p.id}</small></td><td>{p.receipt||'—'}</td><td>{money(p.amount)}</td><td><span className="status">{p.status}</span></td><td>{p.description}</td></tr>)}</tbody></table></div>{role!=='accountant'&&<form className="panel" onSubmit={e=>{e.preventDefault();const f=new FormData(e.target);action('match-payment/',{payment_id:Number(f.get('payment')),receipt:f.get('receipt'),amount:Number(f.get('amount')),verified_statement:f.get('verified')==='on'})}}><h3>Match a merchant statement payment</h3><div className="form-grid"><label>Payment ID<input name="payment" type="number" required/></label><label>M-Pesa receipt<input name="receipt" required/></label><label>Amount (KES)<input name="amount" type="number" min="1" required/></label></div><label className="checkbox"><input type="checkbox" name="verified" required/> I verified this receipt, phone and amount against the merchant statement.</label><button>Match payment</button></form>}</>}{tab==='Reports'&&<><div className="stats">{Object.entries(data.report).map(([k,v])=><div key={k}><span>{statusText(k)}</span><strong>{money(v)}</strong></div>)}</div><p className="muted">Profit uses delivered item revenue and stored buying cost. Review refunds and expenses with your accountant. This is not a tax invoice.</p><a className="button" href={(import.meta.env.VITE_API_URL||'')+'/api/staff/export/'}><Download size={17}/> Export orders CSV</a><h3>Rider balances on outstanding orders</h3>{(data.riders||[]).map(r=><p key={r.id}>{r.username}: {money(data.orders.filter(o=>o.rider_id===r.id&&o.status!=='delivered').reduce((s,o)=>s+Math.max(0,o.total-o.amount_paid),0))}</p>)}</>}{tab==='Activity'&&<div className="table-wrap"><table><thead><tr><th>When</th><th>Who</th><th>Action</th><th>Details</th></tr></thead><tbody>{data.activity.map((a,i)=><tr key={i}><td>{new Date(a.created_at).toLocaleString()}</td><td>{a.actor__username}</td><td>{a.action}</td><td>{JSON.stringify(a.detail)}</td></tr>)}</tbody></table></div>}{tab==='Staff'&&<><p>Manage accounts, role assignments, authenticator secrets and active status in the super admin control room. Never share staff passwords.</p><div className="table-wrap"><table><thead><tr><th>Username</th><th>Role</th><th>Active</th></tr></thead><tbody>{data.staff.map(s=><tr key={s.user__username}><td>{s.user__username}</td><td>{s.role}</td><td>{s.user__is_active?'Yes':'No'}</td></tr>)}</tbody></table></div></>}{tab==='Refunds'&&<><p className="notice">This records a refund request. Money must be returned through your authorised merchant channel and its reference recorded in the control room.</p><form className="panel" onSubmit={e=>{e.preventDefault();const f=new FormData(e.target);action('refunds/',{order_id:Number(f.get('order')),amount:Number(f.get('amount')),reason:f.get('reason')})}}><label>Order<select name="order">{data.orders.filter(o=>o.amount_paid>0).map(o=><option key={o.id} value={o.id}>{o.number} / paid {money(o.amount_paid)}</option>)}</select></label><label>Amount<input name="amount" type="number" min="1" required/></label><label>Reason<textarea name="reason" required/></label><button>Record refund request</button></form>{data.refunds.map(r=><p key={r.id}>{r.order__number} · {money(r.amount)} · {r.status} · {r.reason}</p>)}</>}</>}</main></div>
}
function StaffOrders({data,role,action,busy}){const [filter,setFilter]=useState('all'),[query,setQuery]=useState('');return <><div className="staff-filters"><input placeholder="Search order or phone" aria-label="Search orders" value={query} onChange={e=>setQuery(e.target.value)}/><select aria-label="Filter order status" value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All statuses</option>{[...new Set(data.orders.map(o=>o.status))].map(s=><option key={s} value={s}>{statusText(s)}</option>)}</select></div><div className="staff-cards">{data.orders.filter(o=>(filter==='all'||o.status===filter)&&`${o.number} ${o.phone}`.includes(query)).map(o=><article className="panel order-panel" key={o.id}><div className="section-heading"><h3>{o.number}</h3><span className="status">{statusText(o.status)}</span></div><strong>{o.recipient_name||o.name}</strong><p>{o.landmark}<br/>{o.location}</p><a className="call-link" href={'tel:+'+(o.recipient_phone||o.phone)}><Phone size={16}/> {o.recipient_phone||o.phone}</a><div className="order-lines">{o.items.map((x,i)=><p key={i}>{x.quantity} × {x.name} <span>{x.colour} / {x.size}</span></p>)}</div><p><strong>{o.amount_paid>=o.total?'Fully paid':`Collect balance: ${money(Math.max(0,o.total-o.amount_paid))}`}</strong><small>Delivery {o.amount_paid>=o.delivery_fee?'paid':'unpaid'} · Total {money(o.total)}</small></p>{o.notes&&<p>Note: {o.notes}</p>}{data.riders&&<label>Assign rider<select value={o.rider_id||''} onChange={e=>action(`orders/${o.id}/`,{rider_id:Number(e.target.value)})}><option value="">Choose rider</option>{data.riders.map(r=><option key={r.id} value={r.id}>{r.first_name||r.username}</option>)}</select></label>}{role!=='accountant'&&<div className="order-actions">{(role==='rider'?['on_the_way','delivered','failed']:role==='sales'?['cancelled']:['dispatched','on_the_way','delivered','failed','cancelled','returned']).filter(s=>({confirmed:['dispatched','cancelled'],dispatched:['on_the_way','failed'],on_the_way:['delivered','failed'],delivered:['returned'],failed:['dispatched','returned'],pending_payment:['cancelled'],awaiting_delivery_fee:['cancelled']}[o.status]||[]).includes(s)).map(s=><button className="secondary" disabled={busy} key={s} onClick={()=>{let received=0,receipt='';if(s==='delivered'&&o.total>o.amount_paid){const entered=prompt('Amount collected (KES):',String(o.total-o.amount_paid));if(entered===null)return;received=Number(entered);receipt=prompt('Cash reference or M-Pesa transaction code:')||'';if(!receipt)return}action(`orders/${o.id}/`,{status:s,received,receipt})}}>{statusText(s)}</button>)}</div>}</article>)}</div>{!data.orders.length&&<div className="empty"><Package/><h2>No orders yet.</h2><p>Confirmed customer orders will appear here.</p></div>}</>}
function StaffProducts({products,action}){const [editing,setEditing]=useState(null);return <><button onClick={()=>setEditing({name:'',code:'',description:'',category:'Tops',price:0,cost:0,status:'draft',images:[],variants:[]})}><Plus size={17}/> Add a product</button>{editing&&<form className="panel product-edit" onSubmit={e=>{e.preventDefault();action('products/'+(editing.id?editing.id+'/':''),editing);setEditing(null)}}><h3>{editing.id?'Edit product':'New product'}</h3><div className="form-grid">{['name','code','category','price','cost','sale_price'].map(k=><label key={k}>{statusText(k)}<input required={!['sale_price','cost'].includes(k)} type={['price','cost','sale_price'].includes(k)?'number':'text'} value={editing[k]??''} onChange={e=>setEditing({...editing,[k]:e.target.value})}/></label>)}</div><label>Description<textarea value={editing.description} onChange={e=>setEditing({...editing,description:e.target.value})}/></label><label>Image URLs, one per line<textarea value={editing.images.join('\n')} onChange={e=>setEditing({...editing,images:e.target.value.split('\n').filter(Boolean)})}/></label><label>Status<select value={editing.status} onChange={e=>setEditing({...editing,status:e.target.value})}>{['draft','active','hidden'].map(s=><option key={s}>{s}</option>)}</select></label><p>New variant</p><div className="inline-form"><input aria-label="New colour" id="new-colour" placeholder="Colour"/><input aria-label="New size" id="new-size" placeholder="Size or One size"/><input aria-label="New quantity" id="new-stock" type="number" min="0" defaultValue="0"/><button type="button" onClick={()=>{const colour=document.getElementById('new-colour').value,size=document.getElementById('new-size').value||'One size',stock=Number(document.getElementById('new-stock').value);if(colour)setEditing({...editing,variants:[...editing.variants,{colour,size,stock}]})}}>Add variant</button></div><p>{editing.variants.map(v=>`${v.colour}/${v.size}`).join(', ')}</p><div className="inline-form"><button>Save product</button><button type="button" className="secondary" onClick={()=>setEditing(null)}>Cancel</button></div></form>}<div className="staff-cards">{products.map(p=><article className="panel" key={p.id}><div className="staff-product-header"><img src={p.images[0]} alt=""/><div><small>{p.code} / {p.status}</small><h3>{p.name}</h3><strong>{money(p.sale_price||p.price)}</strong></div><button className="text-link" onClick={()=>setEditing(p)}>Edit</button></div>{p.variants.map(v=><div className="stock-row" key={v.id}><span>{v.colour} / {v.size}</span><strong className={v.stock<=2?'orange':''}>{v.stock} left</strong><button className="text-link" onClick={()=>{const n=prompt('Stock adjustment (positive to restock, negative to remove):');if(n===null||!Number(n))return;const reason=prompt('Reason for adjustment:');if(reason)action(`stock/${v.id}/`,{delta:Number(n),reason})}}>Adjust</button></div>)}</article>)}</div></>}
createRoot(document.getElementById('root')).render(<App/>);
