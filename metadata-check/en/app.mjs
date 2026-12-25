import {parseJPEG,categories,hasMetadata,MAX_BYTES} from './core.mjs';
const $=id=>document.getElementById(id);
let file=null, result=null, outputURL=null, current=0;
const input=$('photo'), resultBox=$('result'), cleanBtn=$('clean'), shareBtn=$('share'), status=$('status');
function revoke(){if(outputURL){URL.revokeObjectURL(outputURL);outputURL=null;}$('download').hidden=true;}
function reset(){current++;file=null;result=null;revoke();resultBox.hidden=true;cleanBtn.disabled=true;shareBtn.disabled=true;$('categories').replaceChildren();status.textContent='';$('share-fallback').hidden=true;}
function row(c){
 const article=document.createElement('article');article.className='metric '+(c.found?'found':'');
 const label=document.createElement('h3');label.textContent=c.label;
 const tag=document.createElement('span');tag.className='badge';tag.textContent=c.found?'FOUND':'NOT FOUND IN CHECKED HEADERS';
 const desc=document.createElement('p');desc.textContent=c.detail;
 article.append(label,tag,desc);return article;
}
function render(r,demo=false){
 result=r;resultBox.hidden=false;
 const cats=categories(r),n=cats.filter(c=>c.found).length;
 $('headline').textContent=demo?'Demo: '+n+' of 6 categories detected':n+' of 6 categories detected';
 $('summary').textContent=r.gps?'This JPEG contains a GPS section.':(hasMetadata(r)?'This JPEG contains metadata.':'No metadata found in the checked headers.');
 if(r.warnings.length)$('warning').textContent='Some metadata could not be checked. '+r.warnings.join(' ');else $('warning').textContent='Not finding these fields does not prove anonymity: information may be visible in the image itself or stored in other metadata formats.';
 $('categories').replaceChildren(...cats.map(row));
 cleanBtn.disabled=demo;shareBtn.disabled=demo;status.textContent=demo?'This example uses synthetic data.':'Check complete. Your photo remained on your device.';
}
async function inspect(f){
 reset();const token=current;
 if(!f)return;
 if(f.size>MAX_BYTES){status.textContent='File exceeds 25 MB. Choose a smaller JPEG.';return;}
 try{
   status.textContent='Checking JPEG…';
   const r=parseJPEG(await f.arrayBuffer());if(token!==current)return;
   file=f;render(r);
 }catch(e){if(token!==current)return;status.textContent=e.message;file=null;}
}
input.addEventListener('change',()=>inspect(input.files[0]));
const drop=$('drop');
for(const type of ['dragenter','dragover'])drop.addEventListener(type,e=>{e.preventDefault();drop.classList.add('over');});
for(const type of ['dragleave','drop'])drop.addEventListener(type,e=>{e.preventDefault();drop.classList.remove('over');});
drop.addEventListener('drop',e=>inspect(e.dataTransfer.files[0]));
$('reset').addEventListener('click',()=>{reset();input.value='';status.textContent='Ready. Choose another JPEG.';});
$('demo').addEventListener('click',()=>{reset();input.value='';render({exif:true,xmp:true,iptc:false,comment:false,gps:true,coordinates:true,make:'Sample camera',model:'Demo',date:'2026:12:24 12:00:00',software:'Editor (demo)',lens:'',serial:false,owner:false,warnings:[]},true);});
async function decode(f){
 if('createImageBitmap' in window)return createImageBitmap(f);
 const url=URL.createObjectURL(f);try{const img=new Image();img.src=url;await img.decode();return img;}finally{URL.revokeObjectURL(url);}
}
cleanBtn.addEventListener('click',async()=>{
 if(!file)return;const token=current,original=file;revoke();cleanBtn.disabled=true;status.textContent='Creating a new JPEG copy…';let img;
 try{
   if(!result.width||!result.height||result.width*result.height>24e6||Math.max(result.width,result.height)>8000)throw Error('To create a copy, choose an image up to 24 megapixels and 8,000 pixels per side.');
   img=await decode(original);const w=img.width||img.naturalWidth,h=img.height||img.naturalHeight;
   if(!w||!h||w*h>24e6||Math.max(w,h)>8000)throw Error('To create a copy, choose an image up to 24 megapixels and 8,000 pixels per side.');
   const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
   const ctx=canvas.getContext('2d',{alpha:false});if(!ctx)throw Error('Your browser does not support creating a copy.');
   ctx.drawImage(img,0,0,w,h);
   const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.94));
   canvas.width=1;canvas.height=1;
   if(token!==current)return;if(!blob)throw Error('Could not create a JPEG copy.');
   if(hasMetadata(parseJPEG(await blob.arrayBuffer())))throw Error('Could not verify removal of standard metadata from this copy.');
   if(token!==current)return;
   outputURL=URL.createObjectURL(blob);const download=$('download');download.href=outputURL;download.download='pi-news-photo-clean.jpg';download.hidden=false;
   status.textContent='A separate copy is ready. The second check found no EXIF, XMP, APP13 or JPEG comments. Your original is unchanged.';
 }catch(e){if(token===current)status.textContent=e.message;}
 finally{img?.close?.();if(token===current)cleanBtn.disabled=false;}
});
shareBtn.addEventListener('click',async()=>{
 if(!result||!file)return;
 const n=categories(result).filter(c=>c.found).length;
 const text='I checked a JPEG: '+n+' of 6 metadata categories detected. Check your photo locally without uploading: https://dima02121976-ui.github.io/pi-news-feed/metadata-check/en/';
 try{
   if(navigator.share){await navigator.share({text});status.textContent='Share menu closed.';return;}
 }catch(e){if(e.name==='AbortError')return;}
 try{if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(text);status.textContent='Privacy-safe text copied. Your photo and metadata values are not shared.';return;}}catch{}
 const f=$('share-fallback');f.hidden=false;f.value=text;f.focus();f.select();status.textContent='Copy the selected text. It contains no metadata values or file name.';
});
window.addEventListener('pagehide',revoke);
