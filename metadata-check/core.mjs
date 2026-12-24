export const MAX_BYTES = 25 * 1024 * 1024;
const text = (b, a, n) => String.fromCharCode(...b.subarray(a, a+n));
const prefix = (b,a,s) => a+s.length<=b.length && text(b,a,s.length)===s;
const cleanAscii = b => {
  let s = new TextDecoder('utf-8',{fatal:false}).decode(b);
  return s.replace(/\0.*$/s,'').replace(/[\x00-\x1f\x7f]/g,' ').trim().slice(0,120);
};
function exif(bytes, out) {
  const d = new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  if (bytes.length<8) throw Error('Короткий заголовок EXIF.');
  const order=text(bytes,0,2); if(!['II','MM'].includes(order))throw Error('Неизвестный порядок байтов EXIF.');
  const le=order==='II';
  const u16 = p => { if (!Number.isInteger(p)||p<0||p+2>bytes.length) throw Error('Выход за границы EXIF.'); return d.getUint16(p,le); };
  const u32 = p => { if (!Number.isInteger(p)||p<0||p+4>bytes.length) throw Error('Выход за границы EXIF.'); return d.getUint32(p,le); };
  if(u16(2)!==42)throw Error('Некорректный TIFF внутри EXIF.');
  const visited = new Set();
  const lengths = {1:1,2:1,3:2,4:4,5:8,6:1,7:1,8:2,9:4,10:8,11:4,12:8};
  function ifd(off){
    if(off<8||visited.has(off))throw Error('Неверная или повторная таблица EXIF.');
    visited.add(off);
    const n=u16(off); if(n>512||off+2+12*n+4>bytes.length)throw Error('Некорректная таблица EXIF.');
    const m=new Map();
    for(let i=0;i<n;i++){
      const p=off+2+i*12, id=u16(p), type=u16(p+2), count=u32(p+4), width=lengths[type];
      if(!width||!count)continue;
      const len=count*width; if(!Number.isSafeInteger(len)||len>bytes.length)continue;
      const at=len<=4?p+8:u32(p+8);
      if(at<0||at+len>bytes.length){out.warnings.push('Некоторые поля EXIF повреждены или выходят за границы.');continue;}
      m.set(id,{type,count,at,len});
    }return m;
  }
  const getText=(m,id)=>{let v=m.get(id);return v?.type===2?cleanAscii(bytes.subarray(v.at,v.at+Math.min(v.len,512))):'';};
  const getPtr=(m,id)=>{let v=m.get(id);return v?.type===4&&v.count===1?u32(v.at):0;};
  const a=ifd(u32(4));
  for (let [id,k] of [[0x010f,'make'],[0x0110,'model'],[0x0131,'software'],[0x0132,'date']]){
    const v=getText(a,id);if(v&&!out[k])out[k]=v;
  }
  if(a.has(0x013b))out.owner=true;
  const ex=getPtr(a,0x8769);
  if(ex){
    const x=ifd(ex);const date=getText(x,0x9003)||getText(x,0x9004);if(date)out.date=date;
    const lens=getText(x,0xa434);if(lens)out.lens=lens;
    if(x.has(0xa431)||x.has(0xa435))out.serial=true;
    if(x.has(0xa430)||x.has(0x9286))out.owner=true;
  }
  const gps=getPtr(a,0x8825);
  if(gps){
    const m=ifd(gps);out.gps=true;
    const lat=m.get(2),lon=m.get(4),latRef=getText(m,1),lonRef=getText(m,3);
    if(lat?.type===5&&lat.count===3&&lon?.type===5&&lon.count===3&&/^[NS]$/i.test(latRef)&&/^[EW]$/i.test(lonRef)){
      function ok(v,max){const a=[0,1,2].map(i=>{let n=u32(v.at+i*8),den=u32(v.at+i*8+4);return den?n/den:Infinity;});return a[0]>=0&&a[0]<=max&&a[1]>=0&&a[1]<60&&a[2]>=0&&a[2]<60&&a[0]+a[1]/60+a[2]/3600<=max;}
      out.coordinates ||= ok(lat,90)&&ok(lon,180);
    }
  }
}
export function parseJPEG(input){
 const b=input instanceof Uint8Array?input:new Uint8Array(input);
 if(b.length>MAX_BYTES)throw Error('Файл больше 25 МБ.');
 if(b.length<4||b[0]!==255||b[1]!==216)throw Error('Это не JPEG. Выберите файл JPG/JPEG.');
 const r={exif:false,xmp:false,iptc:false,comment:false,gps:false,coordinates:false,make:'',model:'',date:'',software:'',lens:'',serial:false,owner:false,warnings:[],segments:0,sos:false,width:0,height:0};
 let p=2;
 while(p<b.length){
   if(b[p++]!==255)throw Error('Повреждён заголовок JPEG.');
   while(p<b.length&&b[p]===255)p++;
   if(p>=b.length)throw Error('Незавершённый маркер JPEG.');
   const marker=b[p++];
   if(marker===217)break;
   if(marker===216||marker===0||marker===1||(marker>=208&&marker<=215))throw Error('Неожиданный маркер в заголовке JPEG.');
   if(p+2>b.length)throw Error('Обрезан сегмент JPEG.');
   const len=b[p]*256+b[p+1];if(len<2||p+len>b.length)throw Error('Неверная длина сегмента JPEG.');
   const at=p+2,end=p+len;
   r.segments++;
   if(r.segments>4096)throw Error('Слишком много сегментов JPEG.');
   if(marker===218){r.sos=true;break;}
   if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(marker)&&end-at>=5){r.height=b[at+1]*256+b[at+2];r.width=b[at+3]*256+b[at+4];}
   if(marker===225&&end-at>=6&&prefix(b,at,'Exif\0\0')){
      r.exif=true;
      try{exif(b.subarray(at+6,end),r);}catch(e){r.warnings.push('EXIF прочитан частично: '+e.message);}
   }else if(marker===225&&((end-at>=29&&prefix(b,at,'http://ns.adobe.com/xap/1.0/\0'))||(end-at>=35&&prefix(b,at,'http://ns.adobe.com/xmp/extension/\0'))))r.xmp=true;
   else if(marker===237)r.iptc=true;
   else if(marker===254)r.comment=true;
   p=end;
 }
 if(!r.sos)throw Error('Не найдено начало изображения JPEG; файл неполный или повреждён.');
 r.warnings=[...new Set(r.warnings)];
 return r;
}
export function categories(r){
 return [
  {label:'Местоположение',found:r.gps,detail:r.coordinates?'Найдены поля широты и долготы. Координаты скрыты.':r.gps?'Есть GPS-раздел, точные координаты не подтверждены.':'GPS-раздел EXIF не обнаружен.'},
  {label:'Устройство',found:!!(r.make||r.model||r.lens),detail:[r.make,r.model,r.lens].filter(Boolean).join(' · ')||'Модель камеры в прочитанном EXIF не обнаружена.'},
  {label:'Дата и время',found:!!r.date,detail:r.date||'Дата в прочитанном EXIF не обнаружена.'},
  {label:'Программа обработки',found:!!r.software,detail:r.software||'Сведения о программе не обнаружены.'},
  {label:'Идентификаторы и автор',found:r.serial||r.owner,detail:r.serial||r.owner?'Найдены поля идентификатора, автора или комментария EXIF. Значения скрыты.':'Такие поля в прочитанном EXIF не обнаружены.'},
  {label:'Дополнительные метаданные',found:r.xmp||r.iptc||r.comment,detail:[r.xmp?'XMP':null,r.iptc?'APP13 (возможные IPTC/Photoshop)':null,r.comment?'JPEG-комментарий':null].filter(Boolean).join(', ')||'XMP, APP13 и JPEG-комментарии не обнаружены.'}
 ];
}
export const hasMetadata = r => r.exif||r.xmp||r.iptc||r.comment;
