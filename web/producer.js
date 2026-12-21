'use strict';
const Producer=(()=>{
 function searchUrl(topic,exact=false){
  const q=new URLSearchParams({action:'query',...(exact?{titles:topic,redirects:1}:{generator:'search',gsrsearch:topic,gsrlimit:5}),prop:'extracts|info|revisions',rvprop:'timestamp',exintro:1,explaintext:1,exlimit:5,inprop:'url',format:'json',origin:'*'});
  return 'https://tr.wikipedia.org/w/api.php?'+q
 }
 function rows(data){
  const found=[];
  for(const a of Object.values(data.query?.pages||{}).sort((a,b)=>a.index-b.index)){
   if(!Number.isInteger(a.lastrevid)||!a.title)continue;
   const source='https://tr.wikipedia.org/w/index.php?oldid='+a.lastrevid;
   const sentences=String(a.extract||'').replace(/\s+/g,' ').split(/(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])/u);
   for(const text of sentences.filter(v=>v.length>=28&&v.length<=176).slice(0,4))
    found.push({source,title:a.title,original:text,date:a.revisions?.[0]?.timestamp?.slice(0,10)||''})
  }
  return found
 }
 function citation(a){
  if(!a||!/^https:\/\/tr\.wikipedia\.org\/w\/index\.php\?oldid=\d+$/.test(a.source))return null;
  const str=k=>String(a[k]||'').slice(0,180);
  return {source:a.source,title:str('title'),original:str('original'),date:str('date')}
 }
 function project(topic,items){
  if(!items.length||items.length>12)throw Error('1–12 cümle seç.');
  const scenes=items.map(({text,source},i)=>{
   if(!text.trim()||text.length>176)throw Error('Seçili her metin 1–176 karakter olmalı.');
   const ref=citation(source);
   const title=ref?.title||topic;
   return {...empty(),tip:i===0&&/dünya|gezegen|uydu|okyanus/i.test(text)?'globe':'type',
    baslik:title.slice(0,78),etiket:topic.slice(0,35)+'  /  '+(i+1),metin:text,speech:text,
    sure:Math.max(4,Math.ceil(text.split(/\s+/).length/2.1)+1),reference:ref,
    kaynak:ref?'Vikipedi yazarları · '+title.slice(0,38)+' · CC BY-SA 4.0':''}
  });
  return {...base(),title:topic,brand:'BİLGİ DEFTERİ',scenes}
 }
 function credits(p){
  const lines=p.scenes.map((s,i)=>s.reference?[i+1+'. '+s.reference.title,s.reference.source,
   'Sürüm tarihi '+(s.reference.date||'bilinmiyor'),'Kaynak metin • '+s.reference.original,'Anlatım • '+s.speech].join('\n'):'').filter(Boolean);
  return lines.length?['Vikipedi yazarları • Metinler seçildi veya uyarlandı.','https://creativecommons.org/licenses/by-sa/4.0/',...lines].join('\n\n'):''
 }
 function split(data,rate,n){
  if(n===1)return [[0,data.length]];
  const step=Math.round(rate*.02),levels=[];
  for(let i=0;i<data.length;i+=step){
   let power=0;
   for(let j=i;j<Math.min(data.length,i+step);j++)power+=data[j]**2;
   levels.push(Math.sqrt(power/step))
  }
  const sorted=[...levels].sort((a,b)=>a-b);
  const gate=Math.max(.002,Math.min(.035,sorted[Math.floor(sorted.length*.95)]*.09));
  const gaps=[];let last=-1;
  levels.forEach((v,i)=>{
   if(v<gate)return;
   if(last>=0&&i-last>=31)gaps.push({at:Math.round((i+last+1)*step/2),length:i-last});
   last=i
  });
  if(gaps.length<n-1)throw Error('Yeterli ara bulunamadı. Cümleler arasında birer saniye sessizlik bırak.');
  const points=[0,...gaps.sort((a,b)=>b.length-a.length).slice(0,n-1).map(g=>g.at).sort((a,b)=>a-b),data.length];
  return points.slice(1).map((b,i)=>[points[i],b])
 }
 return {rows,searchUrl,citation,project,credits,split}
})();
if(typeof module!=='undefined')module.exports=Producer;
function wireProducer(){
 const el=$('production'),list=$('sourceRows'),status=$('prodStatus'),engine=$('narrator');
 let cache=new Map(),session=0;
 if(cap.espeak)engine.add(new Option('eSpeak NG · Türkçe','espeak'));
 if(cap.piper)engine.add(new Option('Piper · Türkçe prova (ticari kullanım için izin gerekir)','piper'));
 if(cap.espeak)engine.value='espeak';
 const feedback=msg=>status.textContent=msg;
 const toggle=()=>{
  $('takeFile').hidden=engine.value!=='file';
  $('voiceLicense').hidden=engine.value!=='piper'
 };
 engine.onchange=toggle;toggle();
 $('openProducer').onclick=()=>{stop();el.showModal();$('topic').focus()};
 $('manualMode').onclick=()=>{el.close();$('draft').click()};
 $('prodBackup').onclick=()=>$('save').click();
 function add(source=null){
  const row=document.createElement('article'),label=document.createElement('label');
  const box=document.createElement('input');box.type='checkbox';box.checked=!source;
  label.append(box,source?source.title+' · '+(source.date?'Sürüm '+source.date:'Tarih eksik'):'Kendi notum · Kaynak eklenmedi');
  row.append(label);
  if(source){
   const link=document.createElement('a');link.textContent='Kaynağı oku';link.href=source.source;link.target='_blank';link.rel='noopener noreferrer';row.append(link)
  }
  const area=document.createElement('textarea');area.value=source?.original||'';area.maxLength=176;area.rows=3;
  area.setAttribute('aria-label','Anlatım metni');area.oninput=()=>box.checked=true;row.append(area);row.source=source;
  list.append(row)
 }
 $('addNote').onclick=()=>{add();list.lastChild.querySelector('textarea').focus()};
 $('research').onclick=async()=>{
  const topic=$('topic').value.trim();if(!topic)return feedback('Önce konuyu yaz.');
  if(list.children.length&&!confirm('Yeni arama bu listedeki metinlerin yerini alacak. Devam edilsin mi?'))return;
  const request=++session;
  $('research').disabled=true;feedback('Türkçe Vikipedi aranıyor…');
  try{
   let found=[];
   for(const exact of [false,true]){
    try{
     const r=await fetch(Producer.searchUrl(topic,exact),{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(12000)});
     if(!r.ok)throw Error();
     const data=await r.json();if(data.error)throw Error();
     found=Producer.rows(data);if(found.length)break
    }catch(e){if(exact)throw e}
   }
   if(request!==session)return;
   if(topic!==$('topic').value.trim())return feedback('Konu değişti. Tekrar ara.');
   if(!found.length)return feedback('Uygun kısa cümle bulunamadı. Konuyu değiştir veya not ekle.');
   list.replaceChildren();found.forEach(v=>add(v));
   feedback(found.length+' cümle bulundu. Kaynağı kontrol et, düzenle ve kullanılacakları işaretle.')
  }catch{feedback('Kaynağa ulaşılamadı. Yeniden ara veya kendi notlarını ekle.')}
  finally{$('research').disabled=false}
 };
 el.onclose=()=>{session++;cache.clear()};
 async function make(render){
  if($('research').disabled)return feedback('Aramanın tamamlanmasını bekle.');
  const id=++session,mode=engine.value;
  const topic=$('topic').value.trim(),items=[...list.children].filter(row=>row.querySelector('input').checked).map(row=>({source:row.source,text:row.querySelector('textarea').value.trim()}));
  const controls=[...el.querySelectorAll('button:not([data-close]),textarea,input,select')];
  try{
   if(!topic)throw Error('Bir konu başlığı yaz.');
   const obj=Producer.project(topic,items);
   if(mode==='file'&&!$('take').files[0])throw Error('Ses dosyasını seç.');
   if(!confirm('İşaretli metinleri onaylıyor musun? Tamamlanınca açık projenin yerini bu bölüm alacak.'))return;
   controls.forEach(x=>x.disabled=true);
   if(mode!=='none'){
    await audio().resume();
    let buffer,ranges;
    if(mode==='file'){
     const file=$('take').files[0];
     if(file.size>35*1024*1024)throw Error('Kayıt en fazla 35 MB olabilir.');
     buffer=await audio().decodeAudioData(await file.arrayBuffer());
     if(buffer.duration>600)throw Error('Kayıt 10 dakikayı aşamaz.');
     ranges=Producer.split(buffer.getChannelData(0),buffer.sampleRate,items.length)
    }
    for(const [i,s] of obj.scenes.entries()){
     if(session!==id)return;
     feedback('Ses hazırlanıyor · '+(i+1)+' / '+items.length);
     let uri;
     if(buffer){
      const [a,b]=ranges[i],chunk=audio().createBuffer(1,b-a,buffer.sampleRate);
      chunk.copyToChannel(buffer.getChannelData(0).subarray(a,b),0);
      uri=await asData(new Blob([wav(chunk)],{type:'audio/wav'}))
     }else{
      const k=mode+'|'+s.speech;
      if(!cache.has(k))cache.set(k,await asData(await post('ses',JSON.stringify({lang:'tr',text:s.speech,engine:mode}),true)));
      uri=cache.get(k)
     }
     s.voice=uri;s.delay=.22;
     const d=await Voice.prepare(s);
     if(d.empty||d.original>59.7||d.buffer.duration>59.4)throw Error('Sahne '+(i+1)+' için sesi kontrol et. Her parça en fazla 59 saniye olmalı.');
     s.sure=Math.max(2,Math.ceil((d.buffer.duration+.55)*10)/10)
    }
   }
   if(session!==id)return;
   if(duration(obj)>600)throw Error('Bölüm çok uzun. Daha az cümle seç.');
   await load(obj);el.close();feedback('');
   if(render){$('export').click();await $('start').onclick()}
  }catch(e){feedback(e.message)}
  finally{controls.forEach(x=>x.disabled=false)}
 }
 $('makeVideo').onclick=()=>make(true);$('makeDraft').onclick=()=>make(false);
 $('getSrt').onclick=()=>$('subs').click();
 $('credits').onclick=()=>dl('kaynaklar.txt',new Blob([Producer.credits(p)],{type:'text/plain;charset=utf-8'}))
}
