import {parseJPEG,categories,hasMetadata,MAX_BYTES} from './core.mjs';
const $=id=>document.getElementById(id);
let file=null, result=null, outputURL=null, current=0;
const input=$('photo'), resultBox=$('result'), cleanBtn=$('clean'), shareBtn=$('share'), status=$('status');
function revoke(){if(outputURL){URL.revokeObjectURL(outputURL);outputURL=null;}$('download').hidden=true;}
function reset(){current++;file=null;result=null;revoke();resultBox.hidden=true;cleanBtn.disabled=true;shareBtn.disabled=true;$('categories').replaceChildren();status.textContent='';$('share-fallback').hidden=true;}
function row(c){
 const article=document.createElement('article');article.className='metric '+(c.found?'found':'');
 const label=document.createElement('h3');label.textContent=c.label;
 const tag=document.createElement('span');tag.className='badge';tag.textContent=c.found?'НАЙДЕНО':'НЕ НАЙДЕНО В ПРОЧИТАННОМ';
 const desc=document.createElement('p');desc.textContent=c.detail;
 article.append(label,tag,desc);return article;
}
function render(r,demo=false){
 result=r;resultBox.hidden=false;
 const cats=categories(r),n=cats.filter(c=>c.found).length;
 $('headline').textContent=demo?'Демо: '+n+' из 6 категорий найдены':n+' из 6 категорий найдены';
 $('summary').textContent=r.gps?'В этом JPEG есть GPS-раздел.':(hasMetadata(r)?'В этом JPEG есть метаданные.':'В проверенных заголовках метаданные не найдены.');
 if(r.warnings.length)$('warning').textContent='Часть метаданных не удалось проверить. '+r.warnings.join(' ');else $('warning').textContent='Отсутствие найденных полей не доказывает анонимность: данные могут быть видны на самом снимке или в других форматах метаданных.';
 $('categories').replaceChildren(...cats.map(row));
 cleanBtn.disabled=demo;shareBtn.disabled=demo;status.textContent=demo?'Это пример на искусственных сведениях.':'Проверка завершена. Фото осталось на устройстве.';
}
async function inspect(f){
 reset();const token=current;
 if(!f)return;
 if(f.size>MAX_BYTES){status.textContent='Файл больше 25 МБ. Выберите JPG меньшего размера.';return;}
 try{
   status.textContent='Проверяю JPEG…';
   const r=parseJPEG(await f.arrayBuffer());if(token!==current)return;
   file=f;render(r);
 }catch(e){if(token!==current)return;status.textContent=e.message;file=null;}
}
input.addEventListener('change',()=>inspect(input.files[0]));
const drop=$('drop');
for(const type of ['dragenter','dragover'])drop.addEventListener(type,e=>{e.preventDefault();drop.classList.add('over');});
for(const type of ['dragleave','drop'])drop.addEventListener(type,e=>{e.preventDefault();drop.classList.remove('over');});
drop.addEventListener('drop',e=>inspect(e.dataTransfer.files[0]));
$('reset').addEventListener('click',()=>{reset();input.value='';status.textContent='Готово. Выберите другой JPEG.';});
$('demo').addEventListener('click',()=>{reset();input.value='';render({exif:true,xmp:true,iptc:false,comment:false,gps:true,coordinates:true,make:'Тестовая камера',model:'Demo',date:'2026:12:24 12:00:00',software:'Редактор (демо)',lens:'',serial:false,owner:false,warnings:[]},true);});
async function decode(f){
 if('createImageBitmap' in window)return createImageBitmap(f);
 const url=URL.createObjectURL(f);try{const img=new Image();img.src=url;await img.decode();return img;}finally{URL.revokeObjectURL(url);}
}
cleanBtn.addEventListener('click',async()=>{
 if(!file)return;const token=current,original=file;revoke();cleanBtn.disabled=true;status.textContent='Создаю новую JPEG-копию…';let img;
 try{
   if(!result.width||!result.height||result.width*result.height>24e6||Math.max(result.width,result.height)>8000)throw Error('Для создания копии выберите фото до 24 мегапикселей и 8000 пикселей по стороне.');
   img=await decode(original);const w=img.width||img.naturalWidth,h=img.height||img.naturalHeight;
   if(!w||!h||w*h>24e6||Math.max(w,h)>8000)throw Error('Для создания копии выберите фото до 24 мегапикселей и 8000 пикселей по стороне.');
   const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
   const ctx=canvas.getContext('2d',{alpha:false});if(!ctx)throw Error('Браузер не поддерживает создание копии.');
   ctx.drawImage(img,0,0,w,h);
   const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.94));
   canvas.width=1;canvas.height=1;
   if(token!==current)return;if(!blob)throw Error('Не получилось создать JPEG-копию.');
   if(hasMetadata(parseJPEG(await blob.arrayBuffer())))throw Error('Не удалось подтвердить очистку стандартных метаданных этой копии.');
   if(token!==current)return;
   outputURL=URL.createObjectURL(blob);const download=$('download');download.href=outputURL;download.download='pi-news-photo-clean.jpg';download.hidden=false;
   status.textContent='Создана отдельная копия. Повторная проверка не обнаружила EXIF, XMP, APP13 или JPEG-комментарии. Оригинал не изменён.';
 }catch(e){if(token===current)status.textContent=e.message;}
 finally{img?.close?.();if(token===current)cleanBtn.disabled=false;}
});
shareBtn.addEventListener('click',async()=>{
 if(!result||!file)return;
 const n=categories(result).filter(c=>c.found).length;
 const text='Я проверил(а) JPEG: найдено '+n+' из 6 категорий метаданных. Проверь свою фотографию локально, без загрузки файла: https://dima02121976-ui.github.io/pi-news-feed/metadata-check/';
 try{
   if(navigator.share){await navigator.share({text});status.textContent='Меню «Поделиться» закрыто.';return;}
 }catch(e){if(e.name==='AbortError')return;}
 try{if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(text);status.textContent='Обезличенный текст скопирован. Фото и значения полей не передаются.';return;}}catch{}
 const f=$('share-fallback');f.hidden=false;f.value=text;f.focus();f.select();status.textContent='Скопируйте выделенный текст. В нём нет значений полей или имени файла.';
});
window.addEventListener('pagehide',revoke);
