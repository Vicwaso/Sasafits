import sample from './sample.json';
export let demo=false;
let csrf='';
export async function api(path,options={}){
  const res=await fetch((import.meta.env.VITE_API_URL||'')+'/api/'+path,{credentials:'include',...options,headers:{'Content-Type':'application/json','X-CSRFToken':csrf,...options.headers},body:options.body?JSON.stringify(options.body):undefined});
  const text=await res.text();let data;
  try{data=JSON.parse(text)}catch{throw Error('The shop server is unavailable. Please try again shortly.')}
  if(!res.ok) throw Error(typeof data==='string'?data:data.detail||Object.entries(data).map(([k,v])=>`${k}: ${Array.isArray(v)?v.join(' '):v}`).join(' '));
  if(data.csrf)csrf=data.csrf;
  return data;
}
export async function catalog(){try{return await api('catalog/')}catch(e){demo=true;return sample}}
export function isDemo(){return demo}
export const money=n=>'KES '+Number(n||0).toLocaleString('en-KE');
export function saved(key,fallback){try{return JSON.parse(localStorage.getItem('sfl-'+key))??fallback}catch{return fallback}}
export function save(key,val){localStorage.setItem('sfl-'+key,JSON.stringify(val))}
