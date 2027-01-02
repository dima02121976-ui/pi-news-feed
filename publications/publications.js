(()=>{"use strict";
const $=id=>document.getElementById(id);
const feeds=[["../feed.xml","Telegram"],["../vk-feed.xml","ВК · RSS"]];
const mediaNS="http://search.yahoo.com/mrss/";
const base="https://dima02121976-ui.github.io/pi-news-feed/";
// Curated, first-party website thumbnails; exact article URLs only. RSS and attachments stay unchanged.
const thumbnailOverrides=Object.freeze({
 "https://t.me/pinews_tools/118":base+"assets/publication-thumbs/post-118.webp",
 "https://t.me/pinews_tools/131":base+"assets/kdeconnect-pinews.jpg",
 "https://t.me/pinews_tools/147":base+"assets/publication-thumbs/post-147.webp",
 "https://t.me/pinews_tools/163":base+"assets/publication-thumbs/post-163.webp",
 "https://t.me/pinews_tools/148":base+"assets/publication-thumbs/post-148.webp",
 "https://t.me/pinews_tools/151":base+"assets/publication-thumbs/post-151.webp",
 "https://t.me/pinews_tools/153":base+"assets/publication-thumbs/post-153.webp",
 "https://t.me/pinews_tools/154":base+"assets/publication-thumbs/post-154.webp",
 "https://t.me/pinews_tools/157":base+"assets/publication-thumbs/post-157.webp",
 "https://t.me/pinews_tools/161":base+"assets/publication-thumbs/post-161.webp",
 "https://t.me/pinews_tools/162":base+"assets/publication-thumbs/post-162.webp",
 "https://t.me/pinews_tools/149":base+"assets/publication-thumbs/post-149.webp",
 "https://t.me/pinews_tools/150":base+"assets/publication-thumbs/post-150.webp",
 "https://t.me/pinews_tools/152":base+"assets/publication-thumbs/post-152.webp",
 "https://t.me/pinews_tools/155":base+"assets/publication-thumbs/post-155.webp",
 "https://t.me/pinews_tools/156":base+"assets/publication-thumbs/post-156.webp",
 "https://t.me/pinews_tools/158":base+"assets/publication-thumbs/post-158.webp",
 "https://t.me/pinews_tools/159":base+"assets/publication-thumbs/post-159.webp",
 "https://t.me/pinews_tools/160":base+"assets/publication-thumbs/post-160.webp",
 "https://t.me/pinews_tools/115":base+"assets/publication-thumbs/post-115.webp",
 "https://t.me/pinews_tools/119":base+"assets/publication-thumbs/post-119.webp",
 "https://t.me/pinews_tools/120":base+"assets/publication-thumbs/post-120.webp",
 "https://t.me/pinews_tools/121":base+"assets/publication-thumbs/post-121.webp",
 "https://t.me/pinews_tools/132":base+"assets/publication-thumbs/post-132.webp",
 "https://t.me/pinews_tools/133":base+"assets/publication-thumbs/post-133.webp",
 "https://t.me/pinews_tools/134":base+"assets/publication-thumbs/post-134.webp",
 "https://t.me/pinews_tools/136":base+"assets/publication-thumbs/post-136.webp",
 "https://t.me/pinews_tools/137":base+"assets/publication-thumbs/post-137.webp",
 "https://t.me/pinews_tools/138":base+"assets/publication-thumbs/post-138.webp",
 "https://t.me/pinews_tools/139":base+"assets/publication-thumbs/post-139.webp",
 "https://t.me/pinews_tools/140":base+"assets/publication-thumbs/post-140.webp",
 "https://t.me/pinews_tools/141":base+"assets/publication-thumbs/post-141.webp",
 "https://t.me/pinews_tools/142":base+"assets/publication-thumbs/post-142.webp",
 "https://t.me/pinews_tools/144":base+"assets/publication-thumbs/post-144.webp",
 "https://t.me/pinews_tools/146":base+"assets/publication-thumbs/post-146.webp",
 "https://t.me/pinews_tools/135":base+"assets/pi-news-brand-cover.webp",
 "https://github.com/dima02121976-ui/pi-news-feed/blob/main/vk/sharex.md":base+"assets/site-thumbs/sharex.webp",
 "https://github.com/dima02121976-ui/pi-news-feed/blob/main/apps/localsend.md":base+"assets/site-thumbs/localsend.webp"
});
const known={
 "https://t.me/pinews_tools/128":{type:"Книга",name:"«Укус Питона» (A Byte of Python)",url:base+"books/byte-of-python/byte-of-python-ru.pdf",bytes:794256},
 "https://t.me/pinews_tools/122":{type:"Книга",name:"Малинка без сюрпризов",url:base+"books/raspi-guide/raspi-guide-ru.pdf",bytes:78410,image:base+"assets/raspi-book-cover.jpg"},
 "https://t.me/pinews_tools/123":{type:"Программа",name:"SumatraPDF — лёгкая читалка PDF"}
};
const str=(el,tag)=>el.getElementsByTagName(tag)[0]?.textContent?.trim()||"";
const norm=s=>s.toLocaleLowerCase("ru").replace(/ё/g,"е");
const safe=s=>{if(typeof s!=="string"||!s.trim())return"";try{const u=new URL(s,base);return u.protocol==="https:"&&!u.username&&!u.password?u.href:""}catch{return""}};
const safeImage=s=>{const u=safe(s);if(!u)return"";let h=new URL(u).hostname;return h==="dima02121976-ui.github.io"||/(^|\.)telesco\.pe$/.test(h)||/(^|\.)telegram\.org$/.test(h)?u:""};
const dateFmt=new Intl.DateTimeFormat("ru-RU",{dateStyle:"medium",timeStyle:"short",timeZone:"Europe/Moscow"});
const num=n=>n.toLocaleString("ru-RU");
const fileSize=n=>n==null?"—":n>=1048576?(n/1048576).toLocaleString("ru-RU",{maximumFractionDigits:2})+" МиБ":(n/1024).toLocaleString("ru-RU",{maximumFractionDigits:1})+" КиБ";
function element(tag,cls,txt){let e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e}
function link(url,txt,cls){let a=element("a",cls,txt);a.href=url;return a}
function classify(title,body,source){
 let t=norm(title);if(/книг|пособи|учебник/.test(t))return"Книга";
 if(/приложение|программ|утилит|windirstat|sharex|sumatrapdf/.test(t)||source==="ВК · RSS"&&/программ|инструмент|анализатор/i.test(body))return"Программа";
 if(/шутк|юмор|анекдот/.test(t))return"Юмор";
 if(/вышло|новост|релиз|обновление/.test(t))return"Новости";
 if(/raspberry|windows|android|linux|3d|провер|как |диагностик/i.test(t))return"Практика";
 return"Другое";
}
// Site policy: omit actual video posts, but leave the original external RSS intact.
function isVideoItem(title,url,item){
 if(url==="https://t.me/pinews_tools/126")return true;
 if(/^\s*(?:🎬|📹|🎥)?\s*(?:короткое\s+)?(?:видео(?:инструкция|урок|обзор)?|ролик)(?:\s|[·:!?]|$)/i.test(title))return true;
 const media=[...item.querySelectorAll("enclosure"),...item.getElementsByTagNameNS(mediaNS,"content")];
 return media.some(el=>String(el.getAttribute("type")||"").toLowerCase().startsWith("video/")||String(el.getAttribute("medium")||"").toLowerCase()==="video"||/\.(?:mp4|webm|mov|m4v)(?:[?#]|$)/i.test(el.getAttribute("url")||""));
}
function readFeed(xml,source){
 const doc=new DOMParser().parseFromString(xml,"application/xml");
 if(doc.querySelector("parsererror")||!doc.querySelector("rss > channel"))throw Error("Некорректный RSS");
 return Array.from(doc.querySelectorAll("channel > item")).flatMap(item=>{
   let title=str(item,"title"),url=safe(str(item,"link"));
   if(!title||!url||isVideoItem(title,url,item)||/^(channel created|pi news pinned (?:a |an )?(?:video|photo|message|file)|pi news unpinned)/i.test(title))return[];
   const raw=str(item,"description"),parsed=new DOMParser().parseFromString(raw,"text/html");
   const body=parsed.body;
   for(const unwanted of body.querySelectorAll("script,style,iframe,object,embed,svg"))unwanted.remove();
   const links=Array.from(body.querySelectorAll("a[href]")).map(a=>({url:safe(a.getAttribute("href")),label:a.textContent.trim()})).filter(a=>a.url&&a.label).slice(0,20);
   const img=body.querySelector("img[src]");
   for(const b of body.querySelectorAll("br"))b.replaceWith(document.createTextNode("\n"));
   for(const p of body.querySelectorAll("p,div,li"))p.append(document.createTextNode("\n"));
   const text=body.textContent.replace(/\u00a0/g," ").replace(/[ \t]+\n/g,"\n").replace(/\n{3,}/g,"\n\n").trim();
   const md=item.getElementsByTagNameNS(mediaNS,"content")[0];
   const ec=item.querySelector("enclosure");
   const k=known[url]||{};
   let bytes=k.bytes??null;
   const contentUrl=safe(ec?.getAttribute("url")||"");
   let attachment=k.url||"";
   if(!attachment&&contentUrl&&!String(ec?.getAttribute("type")||"").startsWith("image/")){
     attachment=contentUrl;
     let length=Number(ec?.getAttribute("length"));if(Number.isSafeInteger(length)&&length>0)bytes=length;
   }
   const ts=Date.parse(str(item,"pubDate"));
   const image=safeImage(thumbnailOverrides[url]||k.image||md?.getAttribute("url")||img?.getAttribute("src")||"");
   return [{title:k.name||title,url,text,links,source,type:k.type||classify(title,text,source),date:Number.isFinite(ts)?ts:null,bytes,attachment,image,chars:[...text].length}];
 });
}
let all=[];
let view="tiles";
try{let v=localStorage.getItem("pinews-publications-view");if(["tiles","list","compact"].includes(v))view=v}catch{}
function setView(v){view=v;document.querySelectorAll("[data-view]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.view===view)));try{localStorage.setItem("pinews-publications-view",v)}catch{}render()}
function dateOrder(a,b,dir){if(a.date==null)return b.date==null?0:1;if(b.date==null)return -1;return dir*(a.date-b.date)}
function sizeOrder(a,b,dir){if(a.bytes==null)return b.bytes==null?0:1;if(b.bytes==null)return -1;return dir*(a.bytes-b.bytes)}
function sortRows(items,key){
 let cmp={new:(a,b)=>dateOrder(a,b,-1),old:(a,b)=>dateOrder(a,b,1),az:(a,b)=>a.title.localeCompare(b.title,"ru"),za:(a,b)=>b.title.localeCompare(a.title,"ru"),long:(a,b)=>b.chars-a.chars,short:(a,b)=>a.chars-b.chars,large:(a,b)=>sizeOrder(a,b,-1),small:(a,b)=>sizeOrder(a,b,1)}[key];
 return items.sort((a,b)=>cmp(a,b)||dateOrder(a,b,-1)||a.title.localeCompare(b.title,"ru")||a.url.localeCompare(b.url));
}
function dateNode(p){if(p.date==null)return element("span","","Дата не подтверждена");const t=element("time","",dateFmt.format(p.date));t.dateTime=new Date(p.date).toISOString();return t}
function meta(p){let m=element("div","meta");m.append(element("span","tag",p.type),element("span","source",p.source),dateNode(p));return m}
function preview(p){
 const c=element("div",p.type==="Книга"?"cover book":"cover");
 const fallback=element("div","fallback");fallback.append(element("strong","","PiNews"),element("span","",p.type));c.append(fallback);
 if(p.image){const img=element("img");img.alt="Иллюстрация к публикации: "+p.title;img.loading="lazy";img.decoding="async";img.referrerPolicy="no-referrer";img.addEventListener("load",()=>fallback.hidden=true);img.addEventListener("error",()=>{img.remove();fallback.hidden=false});c.prepend(img);img.src=p.image;fallback.hidden=true;}
 return c;
}
function actions(p){const box=element("div","actions");box.append(link(p.url,"Открыть публикацию ↗","pill"));if(p.attachment)box.append(link(p.attachment,p.type==="Книга"?"Скачать PDF":"Скачать файл","pill secondary"));return box}
function card(p){
 const a=element("article","post");a.dataset.date=p.date??"";a.dataset.size=p.bytes??"";a.dataset.chars=p.chars;a.dataset.title=p.title;
 const copy=element("div","copy");const h=element("h2");h.append(link(p.url,p.title));let text=p.text.replace(/\s+/g," ").trim();if(text.length>210)text=text.slice(0,207).trimEnd()+"…";
 copy.append(meta(p),h,element("p","excerpt",text),element("p","size",num(p.chars)+" знаков"+(p.bytes!=null?" · файл "+fileSize(p.bytes):"")));
 const d=element("details");d.append(element("summary","","Читать полностью"),element("p","",p.text)); for(const l of p.links)if(l.url!==p.url&&l.url!==p.attachment)d.append(link(l.url,l.label));copy.append(d,actions(p));a.append(preview(p),copy);return a;
}
function table(rows){const w=element("div","table-scroll");const t=element("table");const head=element("thead"),tr=element("tr");for(const h of ["Публикация","Рубрика","Источник","Дата (МСК)","Текст","Файл"])tr.append(element("th","",h));head.append(tr);const b=element("tbody");for(const p of rows){let r=element("tr");r.dataset.date=p.date??"";r.dataset.size=p.bytes??"";r.dataset.chars=p.chars;r.dataset.title=p.title;let title=element("td","title");title.append(link(p.url,p.title),element("span","mini","Открыть публикацию ↗"));r.append(title);for(const [label,value] of [["Рубрика",p.type],["Источник",p.source],["Дата",p.date==null?"Дата не подтверждена":dateFmt.format(p.date)],["Текст",num(p.chars)+" зн."]]){let c=element("td","",value);c.dataset.label=label;if(label==="Дата")c.replaceChildren(dateNode(p));r.append(c)}let f=element("td");f.dataset.label="Файл";if(p.attachment)f.append(link(p.attachment,fileSize(p.bytes)+" ↗"));else f.textContent=fileSize(p.bytes);r.append(f);b.append(r)}t.append(head,b);w.append(t);return w}
function render(){
 const terms=norm($("search").value).trim().split(/\s+/).filter(Boolean);
 const cutoff=$("period").value?Date.now()-Number($("period").value)*86400000:null;
 const items=sortRows(all.filter(p=>(!$("type").value||$("type").value===p.type)&&(!$("source").value||$("source").value===p.source)&&(cutoff==null||p.date!=null&&p.date>=cutoff)&&terms.every(w=>norm(p.title+" "+p.text+" "+p.type+" "+p.source).includes(w))),$("sort").value);
 $("results").className="results "+view;$("results").replaceChildren(...(view==="compact"&&items.length?[table(items)]:items.map(card)));
 $("status").textContent="Показано "+num(items.length)+" из "+num(all.length)+" публикаций ленты";
 $("empty").hidden=items.length>0;
}
for(const id of ["search","type","source","period","sort"])$(id).addEventListener(id==="search"?"input":"change",render);
$("reset").addEventListener("click",()=>{$("search").value="";$("type").value="";$("source").value="";$("period").value="";$("sort").value="new";render()});
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>setView(b.dataset.view)));
document.querySelectorAll("[data-view]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.view===view)));
Promise.allSettled(feeds.map(async ([path,source])=>{const response=await fetch(path,{cache:"no-cache"});if(!response.ok)throw Error("HTTP "+response.status);return readFeed(await response.text(),source)})).then(results=>{
 // Exclude the superseded post and service notice only from the Telegram cards.
 const inactive=new Set(["https://t.me/pinews_tools/117","https://t.me/pinews_tools/135"]);
 const seen=new Set();all=results.flatMap(x=>x.status==="fulfilled"?x.value:[]).filter(p=>{if((p.source==="Telegram"&&inactive.has(p.url))||seen.has(p.url))return false;seen.add(p.url);return true});
 const failed=results.filter(x=>x.status==="rejected").length;
 if(failed){$("alert").hidden=false;$("alert").textContent=failed===results.length?"Лента временно недоступна. Попробуйте обновить страницу или откройте каталог.":"Один из источников временно недоступен. Показаны доступные публикации."}
 render();
}).catch(()=>{$("alert").hidden=false;$("alert").textContent="Лента временно недоступна. Откройте каталог.";render()});
})();