'use strict';
const Stock=(()=>{
 const R=typeof module!=='undefined'?require('./research.js'):Research;
 const limit=35*1024*1024;
 function licensed(label){
  if(/^public domain$/i.test(label))return 'https://creativecommons.org/publicdomain/mark/1.0/';
  if(/^cc0(?: 1.0)?$/i.test(label))return 'https://creativecommons.org/publicdomain/zero/1.0/';
  const cc=/^CC (BY(?:-SA)?) (1\.0|2\.0|2\.5|3\.0|4\.0)$/i.exec(label);
  return cc?'https://creativecommons.org/licenses/'+cc[1].toLowerCase()+'/'+cc[2]+'/':''
 }
 function metadata(input){
  if(!input)return null;
  const source=R.safeURL(input.source,['commons.wikimedia.org']);
  const license=String(input.license||'').trim(),terms=licensed(license);
  const artist=R.plain(input.artist).slice(0,420),title=R.plain(input.title).slice(0,230);
  if(!source.startsWith('https://commons.wikimedia.org/wiki/File:')||!terms||!artist||!title)return null;
  return {source,artist,title,license,terms,video:input.video===true}
 }
 function fileURL(url){
  const valid=R.safeURL(url,['thumb.wikimedia.org','upload.wikimedia.org']);
  if(!valid)return '';
  const x=new URL(valid);
  if(!x.pathname.startsWith('/wikipedia/commons/'))return '';
  return x.origin+x.pathname
 }
 function results(data,video){
  const rows=[];
  for(const page of Object.values(data?.query?.pages||{}).sort((a,b)=>a.index-b.index)){
   const i=page.imageinfo?.[0],meta=i?.extmetadata;
   if(!meta||!i.size||i.duration>1800)continue;
   if(video?(!/^video\/(webm|mp4)$/.test(i.mime)||i.size>limit):!/^image\/(jpeg|png|webp)$/.test(i.mime))continue;
   const stock=metadata({title:page.title.replace(/^File:/,''),source:i.descriptionurl,artist:meta.Artist?.value,
    license:meta.LicenseShortName?.value,video});
   if(!stock)continue;
   const file=fileURL(i.url),thumb=fileURL(i.thumburl);
   const preview=thumb||(!video&&i.size<=limit?file:'');
   if(!file||(!preview&&!video))continue;
   rows.push({stock,preview,file,bytes:i.size,duration:i.duration||0})
  }
  return rows
 }
 function commonsURL(query,video,filename){
  const mode=filename?{titles:'File:'+filename}:{generator:'search',gsrnamespace:6,gsrsearch:'filetype:'+(video?'video':'bitmap')+' '+query,gsrlimit:12};
  return 'https://commons.wikimedia.org/w/api.php?'+new URLSearchParams({
   action:'query',...mode,prop:'imageinfo',iiprop:'url|size|extmetadata|mime',iiurlwidth:960,format:'json',origin:'*'
  })
 }
 async function search(topic,video,signal){
  let q=topic,filename;
  try{
   const url='https://tr.wikipedia.org/w/api.php?'+new URLSearchParams({action:'query',titles:topic,prop:'langlinks|pageimages',lllang:'en',piprop:'name',redirects:1,format:'json',origin:'*'});
   const info=await R.json(url,signal),page=Object.values(info.query.pages)[0];
   q=page.langlinks?.[0]?.['*']||q;
   filename=page.pageimage
  }catch{if(signal.aborted)throw signal.reason}
  const urls=[commonsURL(q,video)];
  if(!video&&filename)urls.unshift(commonsURL(q,false,filename));
  const settled=await Promise.allSettled(urls.map(url=>R.json(url,signal)));
  if(settled.every(x=>x.status==='rejected'))throw Error('Commons yanıt vermedi. Aramayı tekrar dene.');
  const rows=settled.flatMap(x=>results(x.value,video));
  return [...new Map(rows.map(x=>[x.stock.source,x])).values()].slice(0,10)
 }
 async function getBlob(url,signal){
  const r=await fetch(url,{signal,credentials:'omit',referrerPolicy:'no-referrer',redirect:'error'});
  if(!r.ok||Number(r.headers.get('Content-Length'))>limit)throw Error('Dosyaya erişilemiyor veya dosya 35 MB üzerinde.');
  const type=r.headers.get('Content-Type')?.split(';')[0];
  if(!/^(image\/(jpeg|png|webp)|video\/(webm|mp4))$/.test(type))throw Error('Dosya türü desteklenmiyor.');
  const reader=r.body.getReader(),parts=[];let size=0;
  while(true){
   const {done,value}=await reader.read();if(done)break;
   size+=value.length;
   if(size>limit){await reader.cancel();throw Error('Dosya 35 MB sınırını aştı.')}
   parts.push(value)
  }
  return new Blob(parts,{type})
 }
 function permitted(data){
  return typeof data==='string'&&data.length<=Math.ceil(limit/3)*4+64&&/^data:(image\/(png|jpeg|webp)|video\/(webm|mp4));base64,/.test(data)
 }
 function waitFor(video,event,change){
  return new Promise((ok,no)=>{
   function finish(e){
    clearTimeout(timer);
    video.removeEventListener(event,finish);video.removeEventListener('error',finish);
    if(e?.type===event)ok();else no(Error('Klip okunamadı. Daha küçük bir WebM veya MP4 seç.'))
   }
   const timer=setTimeout(finish,15000);
   video.addEventListener(event,finish);video.addEventListener('error',finish);
   try{change()}catch{finish()}
  })
 }
 async function decode(data){
  if(!permitted(data))throw Error('Medya biçimi veya boyutu uygun değil.');
  if(data.startsWith('data:image/')){
   const im=new Image();im.src=data;await im.decode();return im
  }
  const v=document.createElement('video');v.preload='auto';v.muted=true;v.playsInline=true;v.loop=true;
  await waitFor(v,'loadeddata',()=>{v.src=data});
  if(!(v.videoWidth&&v.videoHeight&&v.duration>0&&Number.isFinite(v.duration)))throw Error('Klip süresi okunamadı.');
  v.width=v.videoWidth;v.height=v.videoHeight;
  const poster=sheet(v.width,v.height);poster.getContext('2d').drawImage(v,0,0);
  v.cover=poster;
  v.onseeked=()=>{if(!playing&&!busy&&cur().pic===data)frame()};
  return v
 }
 async function materialize(item,signal){
  const video=item.stock.video;
  let blob;
  try{blob=await getBlob(video?item.file:item.preview,signal)}
  catch(e){
   if(video||item.preview===item.file||item.bytes>limit||signal.aborted)throw e;
   blob=await getBlob(item.file,signal)
  }
  if(video!==blob.type.startsWith('video/'))throw Error('Medya türü değişti.');
  const pic=await asData(blob);
  const image=await decode(pic);
  return {pic,stock:item.stock,image}
 }
 function at(p,t){
  const [i,sec]=locate(p,t),s=p.scenes[i];
  const v=s.pic&&images.get(s.pic);
  if(!v?.cover||['polka','code','physics','model'].includes(s.tip))return [];
  if(s.tip!=='film')return [v,sec%v.duration];
  // A film shot plays once and holds its last frame when the scene runs longer.
  const end=Math.max(0,v.duration-.02);
  return [v,Math.min(sec,end),sec>=end,true]
 }
 let active;
 function pause(){
  active?.pause();active=null
 }
 function follow(p,t,realtime){
  const [v,sec,held,film]=at(p,t);
  if(active!==v)pause();
  if(!v)return;
  if(film)v.loop=false;
  if(!v.seeking&&Math.abs(v.currentTime-sec)>(realtime?.15:.003))v.currentTime=sec;
  if(held){if(active===v)pause();return}
  if(realtime&&active!==v){active=v;v.play().catch(()=>{if(active===v)active=null})}
 }
 async function seek(p,t){
  const [v,sec]=at(p,t);
  if(!v||(!v.seeking&&Math.abs(v.currentTime-sec)<.00001))return;
  await waitFor(v,'seeked',()=>{v.currentTime=sec})
 }
 return {metadata,results,commonsURL,search,permitted,materialize,decode,pause,follow,seek}
})();
if(typeof module!=='undefined')module.exports=Stock;


function webLink(text,url){
 const a=document.createElement('a');a.textContent=text;a.href=url;
 a.target='_blank';a.rel='noopener noreferrer';return a
}
function wireStock(){
 const popup=$('stockPicker'),results=$('stockResults'),info=$('stockStatus');
 let receive,request;
 function clear(){
  request?.abort();
  for(const v of results.querySelectorAll('video')){v.pause();v.removeAttribute('src');v.load()}
  results.replaceChildren()
 }
 popup.onclose=clear;
 function card(item){
  const m=item.stock,el=document.createElement('article');
  const media=document.createElement(m.video?'video':'img');
  if(m.video){
   media.controls=true;media.muted=true;media.preload='none';media.playsInline=true;
   if(item.preview)media.poster=item.preview;
   media.src=item.file
  }else{
   media.alt=m.title;media.loading='lazy';media.referrerPolicy='no-referrer';
   media.src=item.preview;
   if(item.bytes<=35*1024*1024)media.onerror=()=>{media.onerror=null;media.src=item.file}
  }
  const title=document.createElement('strong');title.textContent=m.title;
  const artist=document.createElement('span');artist.textContent=m.artist;
  const choose=document.createElement('button');choose.textContent=m.video?'Klibi seç · '+Math.ceil(item.bytes/1048576)+' MB':'Fotoğrafı seç';
  el.append(media,title,artist,webLink('Kaynak',m.source),webLink(m.license,m.terms),choose);
  choose.onclick=async()=>{
   const callback=receive,ctrl=request;
   for(const b of results.querySelectorAll('button'))b.disabled=true;
   $('stockFind').disabled=true;info.textContent='Dosya ve kullanım bilgileri alınıyor…';
   try{
    const asset=await Stock.materialize(item,AbortSignal.any([ctrl.signal,AbortSignal.timeout(45000)]));
    if(ctrl.signal.aborted||!popup.open)return;
    callback(asset);popup.close()
   }catch(e){if(!ctrl.signal.aborted)info.textContent='Aktarılamadı. '+e.message}
   finally{for(const b of results.querySelectorAll('button'))b.disabled=false;$('stockFind').disabled=false}
  };
  return el
 }
 async function find(){
  const topic=$('stockQuery').value.trim();if(!topic)return;
  clear();const ctrl=request=new AbortController();
  info.textContent='Wikimedia Commons aranıyor…';
  try{
   const items=await Stock.search(topic,$('stockType').value==='clip',AbortSignal.any([ctrl.signal,AbortSignal.timeout(20000)]));
   if(ctrl.signal.aborted)return;
   results.replaceChildren(...items.map(card));
   info.textContent=items.length?items.length+' sonuç · Kullanmadan önce eser sahibi ve lisansı doğrula.':'Uygun dosya bulunamadı. İngilizce bir terimle de deneyebilirsin.'
  }catch(e){if(!ctrl.signal.aborted)info.textContent=e.message}
 }
 $('stockFind').onclick=find;
 $('stockQuery').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();find()}};
 $('stockType').onchange=find;
 function open(query,apply){
  stop();clear();receive=apply;$('stockQuery').value=query.slice(0,80);$('stockType').value='photo';
  info.textContent='Aramak için bir konu yaz.';$('stockFind').disabled=false;
  popup.showModal();$('stockQuery').select()
 }
 $('stockSearch').onclick=()=>{
  const scene=cur();
  open(scene.baslik,({pic,stock,image})=>{
   scene.pic=pic;scene.stock=stock;images.set(pic,image);thumb(idx);sync();frame();saveSoon()
  })
 };
 return open
}
