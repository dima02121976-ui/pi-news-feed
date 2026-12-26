(()=>{"use strict";
const base="/pi-news-feed/";
const normal=s=>String(s??"").normalize("NFKC").toLocaleLowerCase("ru").replace(/ё/g,"е");
const tokens=s=>normal(s).trim().split(/[^\p{L}\p{N}_+-]+/u).filter(Boolean).slice(0,20);
function match(row,q,group=""){if(group&&row.group!==group)return false;const source=normal([row.title,row.desc,row.keywords,row.group].join(" "));return tokens(q).every(t=>source.includes(t))}
function score(row,q){const ts=tokens(q),title=normal(row.title);return ts.reduce((n,t)=>n+(title.includes(t)?3:0)+(normal(row.keywords).includes(t)?1:0),0)}
function find(rows,q,group=""){return rows.filter(r=>match(r,q,group)).sort((a,b)=>score(b,q)-score(a,q)||a.title.localeCompare(b.title,"ru"))}
function filterDownloads(rows,{os="",format="",license="",maxBytes=""}={}){return rows.filter(r=>(!os||r.os.includes(os))&&(!format||r.format===format)&&(!license||r.licenseGroup===license)&&(!maxBytes||(Number.isFinite(r.bytes)&&r.bytes<=Number(maxBytes))))}
function safeExternal(raw,origin){try{let u=new URL(String(raw),origin+base);if(u.protocol!=="https:"||u.username||u.password)return "";if(u.origin===origin&&u.pathname.startsWith(base))return u.href;if(u.hostname==="t.me"&&/^\/pinews_tools\/\d+$/.test(u.pathname))return u.href;if(u.hostname==="github.com"&&u.pathname.startsWith("/dima02121976-ui/pi-news-feed/blob/main/"))return u.href;return ""}catch{return ""}}
function newer(rows){return rows.filter(r=>Number.isFinite(r.date)&&r.date>0).sort((a,b)=>b.date-a.date||a.title.localeCompare(b.title,"ru"))}
function selectPaths(rows,paths){const map=new Map(rows.map(r=>[r.url,r]));return [...new Set(paths)].filter(x=>map.has(x)).map(x=>map.get(x))}
const FAV="pinews.favourites.v1",HIST="pinews.recent.v1",HIST_ON="pinews.recent.enabled.v1";
function get(key,fallback){try{const a=localStorage.getItem(key);return a===null?fallback:JSON.parse(a)}catch{return fallback}}
function put(key,value){try{localStorage.setItem(key,JSON.stringify(value));return true}catch{return false}}
function paths(key,valid){const a=get(key,[]);return Array.isArray(a)?[...new Set(a)].filter(p=>valid.has(p)).slice(0,100):[]}
function addPath(old,path,limit=100){return [path,...old.filter(p=>p!==path)].slice(0,limit)}
const E=(tag,txt,cls)=>{let e=document.createElement(tag);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e};
function A(url,txt,cls){const a=E("a",txt,cls);a.href=url;return a}
const child=(n,key)=>Array.from(n.children).find(e=>e.localName===key)?.textContent?.trim()||"";
async function readFeed(path,source){
  const response=await fetch(base+path,{cache:"no-cache",credentials:"omit",referrerPolicy:"no-referrer"});
  if(!response.ok)throw Error("RSS: "+response.status);
  const x=new DOMParser().parseFromString(await response.text(),"application/xml");
  if(x.querySelector("parsererror")||!x.querySelector("rss > channel"))throw Error("Некорректный RSS");
  const rows=[];for(const n of x.querySelectorAll("channel > item")){
    const title=child(n,"title"),url=safeExternal(child(n,"link"),location.origin);if(!title||!url||/^(channel created|pi news pinned|pi news unpinned)/i.test(title))continue;
    const raw=child(n,"description");
    // Parse in an inert template: no images, scripts, or network insertions.
    let tpl=document.createElement("template");tpl.innerHTML=raw;
    tpl.content.querySelectorAll("script,style,svg,iframe,object,embed").forEach(e=>e.remove());
    const full=(tpl.content.textContent||"").replace(/\s+/g," ").trim().slice(0,4000);
    const date=Date.parse(child(n,"pubDate"));
    rows.push({title,url,desc:full.slice(0,250),keywords:full,group:"Публикации",source,date})
  }return rows
}
async function feeds(){const p=await Promise.allSettled([readFeed("feed.xml","Telegram"),readFeed("vk-feed.xml","ВК · редакционный RSS")]);const out=[],seen=new Set();for(const a of p)if(a.status==="fulfilled")for(const r of a.value)if(!seen.has(r.url)){seen.add(r.url);out.push(r)}return {rows:out,ok:p.filter(x=>x.status==="fulfilled").length}}
window.PiNewsCore=Object.freeze({base,normal,tokens,match,find,filterDownloads,safeExternal,newer,selectPaths,get,put,paths,addPath,FAV,HIST,HIST_ON,E,A,feeds});
})();