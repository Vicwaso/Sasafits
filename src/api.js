export let demo=false;
let csrf='';
export async function api(path,options={}){
  const res=await fetch((import.meta.env.VITE_API_URL||'')+'/api/'+path,{credentials:'include',signal:AbortSignal.timeout(15000),...options,headers:{'Content-Type':'application/json','X-CSRFToken':csrf,...options.headers},body:options.body?JSON.stringify(options.body):undefined});
  const text=await res.text();let data;
  try{data=JSON.parse(text)}catch{throw Error('The shop server is unavailable. Please try again shortly.')}
  if(!res.ok) throw Error(typeof data==='string'?data:data.detail||Object.entries(data).map(([k,v])=>`${k}: ${Array.isArray(v)?v.join(' '):v}`).join(' '));
  if(data.csrf)csrf=data.csrf;
  return data;
}
export async function catalog(){
  try{demo=false;return await api('catalog/')}
  catch(e){
    if(import.meta.env.VITE_DEMO_MODE==='true'){demo=true;return (await import('./sample.json')).default}
    throw Error('The shop is temporarily unavailable. Please try again shortly. Your bag is saved.');
  }
}
export function isDemo(){return demo}
export const money=n=>'KES '+Number(n||0).toLocaleString('en-KE');
export function saved(key,fallback){try{return JSON.parse(localStorage.getItem('sfl-'+key))??fallback}catch{return fallback}}
export function save(key,val){localStorage.setItem('sfl-'+key,JSON.stringify(val))}
