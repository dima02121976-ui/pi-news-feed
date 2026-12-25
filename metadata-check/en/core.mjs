import { parseJPEG as parseBase, hasMetadata, MAX_BYTES } from '../core.mjs';
export {hasMetadata,MAX_BYTES};
const translations = new Map([["Короткий заголовок EXIF.","EXIF header is too short."],["Неизвестный порядок байтов EXIF.","Unknown EXIF byte order."],["Выход за границы EXIF.","Read outside EXIF boundaries."],["Некорректный TIFF внутри EXIF.","Invalid TIFF data inside EXIF."],["Неверная или повторная таблица EXIF.","Invalid or repeated EXIF table."],["Некорректная таблица EXIF.","Invalid EXIF table."],["Некоторые поля EXIF повреждены или выходят за границы.","Some EXIF fields are damaged or out of bounds."],["Файл больше 25 МБ.","File exceeds 25 MB."],["Это не JPEG. Выберите файл JPG/JPEG.","This is not a JPEG. Choose a JPG/JPEG file."],["Повреждён заголовок JPEG.","Damaged JPEG header."],["Незавершённый маркер JPEG.","Incomplete JPEG marker."],["Неожиданный маркер в заголовке JPEG.","Unexpected marker in the JPEG header."],["Обрезан сегмент JPEG.","Truncated JPEG segment."],["Неверная длина сегмента JPEG.","Invalid JPEG segment length."],["Слишком много сегментов JPEG.","Too many JPEG segments."],["EXIF прочитан частично: ","EXIF was partially read: "],["Не найдено начало изображения JPEG; файл неполный или повреждён.","JPEG image start was not found; the file is incomplete or damaged."]]);
function translate(message){
 const prefix = 'EXIF прочитан частично: ';
 if(message.startsWith(prefix))return translations.get(prefix)+translate(message.slice(prefix.length));
 return translations.get(message)||'Unable to read this part of the JPEG.';
}
export function parseJPEG(input){
 try{const r=parseBase(input);return {...r,warnings:r.warnings.map(translate)};}
 catch(e){throw Error(translate(e.message));}
}
export function categories(r){
 return [
  {label:'Location',found:r.gps,detail:r.coordinates?'Latitude and longitude fields detected. Coordinates are hidden.':r.gps?'A GPS section exists; exact coordinates are not confirmed.':'No EXIF GPS section detected.'},
  {label:'Device',found:!!(r.make||r.model||r.lens),detail:[r.make,r.model,r.lens].filter(Boolean).join(' · ')||'No camera model found in the checked EXIF.'},
  {label:'Date and time',found:!!r.date,detail:r.date||'No date found in the checked EXIF.'},
  {label:'Editing software',found:!!r.software,detail:r.software||'No software information detected.'},
  {label:'Identifiers and author',found:r.serial||r.owner,detail:r.serial||r.owner?'Identifier, author or EXIF comment fields detected. Values are hidden.':'No such fields found in the checked EXIF.'},
  {label:'Additional metadata',found:r.xmp||r.iptc||r.comment,detail:[r.xmp?'XMP':null,r.iptc?'APP13 (possible IPTC/Photoshop)':null,r.comment?'JPEG comment':null].filter(Boolean).join(', ')||'No XMP, APP13 or JPEG comments detected.'}
 ];
}
