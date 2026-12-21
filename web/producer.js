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
 const sources=typeof module!=='undefined'?require('./research.js'):Research;
 const {citation,credits}=sources;
 function project(topic,items){
  if(!items.length||items.length>12)throw Error('1–12 cümle seç.');
  const scenes=items.map(({text,source,comparison,pic,stock,heading},i)=>{
   if(!text.trim()||text.length>176)throw Error('Seçili her metin 1–176 karakter olmalı.');
   const ref=citation(source);
   const title=ref?.kind==='wiki'?ref.title:topic;
   return {...empty(),tip:i===0&&/dünya|gezegen|uydu|okyanus/i.test(text)?'globe':'type',
    baslik:(heading?.trim()||title).slice(0,78),etiket:topic.slice(0,35)+'  /  '+(i+1),metin:text,speech:text,
    comparison:citation(comparison),pic:pic||'',stock:stock||null,
    sure:Math.max(4,Math.ceil(text.split(/\s+/).length/2.1)+1),reference:ref,
    kaynak:ref?.kind==='wiki'?'Vikipedi yazarları · '+title.slice(0,38)+' · CC BY-SA 4.0':ref?ref.title.slice(0,85):''}
  });
  return {...base(),title:topic,brand:'BİLGİ DEFTERİ',scenes}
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

// The draft has its own IndexedDB key. Opening it never replaces the current edit.
async function wireProducer(openStock){
 const el=$('production'),engine=$('narrator'),topic=$('topic'),list=$('sourceRows');
 const steps=['sourcesStep','planStep','produceStep'],tabs=['goSources','goPlan','goProduce'];
 const feedback=text=>$('prodStatus').textContent=text;
 const make=(tag,text='',cls='')=>{
  const n=document.createElement(tag);n.textContent=text;n.className=cls;return n
 };
 const button=(text,action)=>{const b=make('button',text);b.onclick=action;return b};
 const selected=()=>rows.filter(r=>r.checked);
 let rows=[],step=0,timer,task,file=null;
 if(cap.espeak)engine.add(new Option('eSpeak NG · Türkçe','espeak'));
 if(cap.piper)engine.add(new Option('Piper · Türkçe prova (ticari izin gerekir)','piper'));
 if(cap.espeak)engine.value='espeak';
 const toggle=()=>{
  $('takeFile').hidden=engine.value!=='file';$('voiceLicense').hidden=engine.value!=='piper';
  $('takeInfo').textContent=file?'Taslakta kayıtlı • '+file.name:''
 };
 function save(){
  clearTimeout(timer);
  const state=$('draftState'),fail=()=>state.textContent='Taslak yalnızca bu sekmede';
  try{
   const tx=db.transaction('plans','readwrite');
   tx.objectStore('plans').put({topic:topic.value,rows:rows.map(({suggestion,...data})=>data),step,mode:engine.value,file},'production-v1');
   tx.oncomplete=()=>state.textContent='Taslak cihazda kayıtlı';
   tx.onabort=fail
  }catch{fail()}
 }
 function schedule(){
  clearTimeout(timer);timer=setTimeout(save,400)
 }
 if(db){
  const draft=await new Promise(ok=>{
   const r=db.transaction('plans').objectStore('plans').get('production-v1');
   r.onsuccess=()=>ok(r.result);r.onerror=()=>ok()
  });
  if(draft?.rows?.length){
   topic.value=draft.topic;rows=draft.rows;file=draft.file;
   step=steps[draft.step]?draft.step:0;
   engine.value=draft.mode;if(!engine.value)engine.value='none';
   $('draftState').textContent='Taslak geri yüklendi'
  }
 }
 window.addEventListener('pagehide',()=>{if(el.open)save()});
 function setTask(controller){
  task=controller;
  for(const node of el.querySelectorAll('button:not([data-close]),input,textarea,select')){
   if(task){node.dataset.wasDisabled=node.disabled?'1':'0';node.disabled=true}
   else if(node.dataset.wasDisabled!==undefined){node.disabled=node.dataset.wasDisabled==='1';delete node.dataset.wasDisabled}
  }
 }
 function updateCount(){
  $('selectedCount').textContent=selected().length+' / 12 sahne seçildi';
 }
 function renderSources(){
  list.replaceChildren();updateCount();
  for(const row of rows){
   const ref=row.source,card=make('article'),label=make('label'),check=make('input');
   check.type='checkbox';check.checked=row.checked;
   check.onchange=()=>{
    if(check.checked&&selected().length>=12){check.checked=false;return feedback('En çok 12 sahne seçebilirsin.')}
    row.checked=check.checked;updateCount();schedule()
   };
   label.append(check,ref?Research.label(ref)+' · '+Research.dateLabel(ref):'Not · Kaynak eksik');
   card.append(label);
   if(ref)card.append(webLink('Kaynağı oku',ref.source),make('strong',ref.title));
   card.append(make('p',ref?.original||row.text));list.append(card)
  }
 }
 function drawPlan(){
  const plan=$('scenePlan'),chosen=selected();
  plan.replaceChildren();$('planSummary').textContent=chosen.length+' sahne · seçilen sırada';
  for(const [i,row] of chosen.entries()){
   const ref=row.source,card=make('article'),top=make('div','','row');
   const move=delta=>{
    const a=rows.indexOf(row),b=rows.indexOf(chosen[i+delta]);
    [rows[a],rows[b]]=[rows[b],rows[a]];drawPlan();save()
   };
   const up=button('Yukarı',()=>move(-1)),down=button('Aşağı',()=>move(1));
   up.disabled=!i;down.disabled=i===chosen.length-1;
   top.append(make('strong','Sahne '+(i+1)),make('span','','spacer'),up,down);
   const heading=make('input');heading.maxLength=78;heading.value=row.heading||'';
   heading.placeholder=ref?.kind==='wiki'?ref.title:topic.value;heading.setAttribute('aria-label','Sahne '+(i+1)+' başlığı');
   heading.oninput=()=>{row.heading=heading.value;schedule()};
   const area=make('textarea');area.value=row.text;area.maxLength=176;area.rows=3;
   area.setAttribute('aria-label','Sahne '+(i+1)+' anlatımı');
   area.placeholder='Anlatımı kendi cümlelerinle yaz';
   const compare=make('select'),review=make('div','','review');
   compare.setAttribute('aria-label','İkinci kaynak');
   compare.add(new Option('Karşılaştırmak için ikinci kaynak seç',''));
   for(const [j,other] of rows.entries()){
    if(!other.source||other===row||other.source.source===ref?.source)continue;
    const r=other.source;
    const opt=new Option(Research.label(r)+' · '+r.title.slice(0,40)+' · '+r.original.slice(0,55),j);
    compare.add(opt);
    if(row.comparison?.source===r.source&&row.comparison.original===r.original)opt.selected=true
   }
   if(compare.options.length===1){compare.options[0].text='Karşılaştırmak için kaynaklar adımında başka bir kaynak ekle';compare.disabled=true}
   function reviewText(){
    review.replaceChildren();
    for(const entry of [ref,row.comparison]){
     if(!entry)continue;
     const div=make('div');
     div.append(webLink(Research.label(entry)+' · '+Research.dateLabel(entry),entry.source),make('p',entry.original));
     review.append(div)
    }
    const warnings=Research.warnings(row.text,ref,row.comparison);
    if(warnings.length)review.append(make('p',warnings.join(' '),'warning'))
   }
   area.oninput=()=>{row.text=area.value;delete row.audio;reviewText();schedule()};
   compare.onchange=()=>{row.comparison=compare.value===''?null:rows[+compare.value].source;reviewText();save()};
   reviewText();
   const media=make('div','','row chosenMedia');
   media.append(button(row.pic?'Medyayı değiştir':'Medya seç',()=>openStock(ref?.kind==='wiki'?ref.title:topic.value,asset=>{
    row.pic=asset.pic;row.stock=asset.stock;drawPlan();save()
   })));
   if(row.pic){
    const sample=make(row.stock.video?'video':'img');sample.src=row.pic;
    if(row.stock.video){sample.muted=true;sample.controls=true;sample.playsInline=true}
    media.prepend(sample);
    media.append(webLink(row.stock.artist+' · '+row.stock.license,row.stock.source),
     button('Kaldır',()=>{delete row.pic;delete row.stock;drawPlan();save()}))
   }else if(row.suggestion){
    const item=row.suggestion,img=make('img');img.referrerPolicy='no-referrer';img.src=item.preview;img.alt=item.stock.title;
    media.prepend(img);
    media.append(webLink(item.stock.artist+' · '+item.stock.license,item.stock.source),
     button('Öneriyi kullan',async()=>{
      await run(async signal=>{
       const next=await Stock.materialize(item,signal);signal.throwIfAborted();
       row.pic=next.pic;row.stock=next.stock;delete row.suggestion;drawPlan();save()
      })
     }))
   }
   card.append(top,heading,area,compare,review,media);plan.append(card)
  }
 }
 function progress(next){
  const items=selected();
  if(next>0&&(!topic.value.trim()||!items.length||items.length>12))return feedback('Bir konu yaz ve 1–12 metin seç.');
  if(next===2&&items.some(r=>!r.text.trim()))return feedback('Boş sahne metinlerini tamamla.');
  step=next;feedback('');
  steps.forEach((s,i)=>{$(s).hidden=i!==step;$(tabs[i]).setAttribute('aria-pressed',String(i===step))});
  if(!step)renderSources();
  if(step===1)drawPlan();
  if(step===2){
   const alerts=items.filter(r=>Research.warnings(r.text,r.source,r.comparison).length);
   $('productionSummary').replaceChildren(make('strong',topic.value),
    make('p',items.length+' sahne · '+items.filter(r=>r.pic).length+' medya · '+items.filter(r=>r.comparison).length+' karşılaştırma'));
   if(alerts.length)$('productionSummary').append(make('p',alerts.length+' sahnede eksik kayıt veya farklı sayılar var. Sahne planını kontrol et.','warning'));
   toggle()
  }
  el.scrollTop=0;schedule()
 }
 async function run(fn){
  if(task)return;
  const controller=new AbortController();setTask(controller);
  try{await fn(controller.signal)}
  catch(e){if(!controller.signal.aborted)feedback(e.message+' Aynı adımı tekrar deneyebilirsin.')}
  finally{if(controller===task)setTask(null)}
 }
 tabs.forEach((key,i)=>$(key).onclick=()=>progress(i));
 $('toPlan').onclick=()=>progress(1);$('backResearch').onclick=()=>progress(0);$('toProduce').onclick=()=>progress(2);
 $('openProducer').onclick=()=>{stop();el.showModal();progress(step);if(!step)topic.focus()};
 el.onclose=()=>{task?.abort();setTask(null);save()};
 $('manualMode').onclick=()=>{el.close();$('draft').click()};
 $('prodBackup').onclick=()=>$('save').click();
 engine.onchange=()=>{toggle();save()};
 $('take').onchange=e=>{
  const f=e.target.files[0];if(!f)return;
  if(f.size>35*1024*1024){e.target.value='';return feedback('Kayıt en fazla 35 MB olabilir.')}
  file=f;toggle();save()
 };
 topic.oninput=schedule;
 $('clearDraft').onclick=()=>{
  if(!confirm('Yalnızca üretim taslağı, kayıt ve medya seçimlerini temizle? Editördeki proje korunur.'))return;
  rows=[];file=null;topic.value=$('take').value='';progress(0);save()
 };
 $('addNote').onclick=()=>{$('noteWarning').textContent='';$('noteDialog').showModal()};
 $('insertNote').onclick=()=>{
  const text=$('manualText').value.trim(),url=$('manualURL').value.trim();
  if(!text)return $('noteWarning').textContent='İlgili metni ekle.';
  const source=Research.citation({kind:'manual',source:url,title:$('manualTitle').value,original:text,date:$('manualDate').value});
  if(url&&!source)return $('noteWarning').textContent='Geçerli bir HTTPS bağlantısı gir.';
  rows.push({source,text:text.slice(0,176),checked:selected().length<12});
  for(const id of ['manualText','manualURL','manualTitle','manualDate'])$(id).value='';
  $('noteDialog').close();renderSources();list.scrollTop=list.scrollHeight;save()
 };
 $('research').onclick=()=>run(async signal=>{
  const term=topic.value.trim();if(!term)return feedback('Önce konuyu yaz.');
  feedback('Vikipedi ve Crossref aranıyor…');
  const {found,failed}=await Research.search(term,AbortSignal.any([signal,AbortSignal.timeout(24000)]));
  signal.throwIfAborted();
  const fresh=found.filter(v=>!rows.some(r=>r.source?.source===v.source&&r.source.original===v.original));
  // Keep the existing selection, manual notes, and reviewed changes on retry.
  for(const source of fresh.slice(0,Math.max(0,80-rows.length))){
   rows.push({source,text:source.kind==='paper'?'':source.original,checked:false})
  }
  renderSources();save();
  feedback([found.length?found.length+' metin bulundu. Makale özeti seçtiğinde anlatımı sahne planında kendin yaz.':'Yeni kayıt bulunamadı. Başka terim dene veya kendi notunu ekle.',
   failed.length?failed.join(' ve ')+' yanıt vermedi.':'',rows.length>=80?'Liste dolu. Yeni aramadan önce taslağı temizle.':''].join(' '))
 });
 $('matchPics').onclick=()=>run(async signal=>{
  const chosen=selected().filter(row=>!row.pic);
  if(!chosen.length)return feedback('Her sahnede medya var.');
  if(!confirm('Konu ve seçili Vikipedi başlıkları Commons ve Vikipedi’ye gönderilsin mi? Notların ve kayıtların cihazda kalır.'))return;
  const groups=new Map(),used=new Set(selected().map(r=>r.stock?.source));
  let count=0;
  for(const row of chosen){
   const q=row.source?.kind==='wiki'?row.source.title:topic.value;
   if(!groups.has(q)){
    feedback('Öneriler aranıyor · '+q);
    try{groups.set(q,await Stock.search(q,false,AbortSignal.any([signal,AbortSignal.timeout(18000)])))}
    catch{groups.set(q,[])}
   }
   signal.throwIfAborted();
   row.suggestion=groups.get(q).find(i=>!used.has(i.stock.source));
   if(row.suggestion){used.add(row.suggestion.stock.source);count++}
  }
  drawPlan();feedback(count?count+' öneri bulundu. Yalnızca onayladığın görseller eklenir.':'Uygun öneri yok. Medya seç ile farklı bir arama yapabilirsin.')
 });
 async function produce(render,signal){
  const mode=engine.value,items=selected();
  const obj=Producer.project(topic.value.trim(),items);
  if(mode==='file'&&!file)throw Error('Ses dosyasını seç.');
  if(!confirm('Seçili sahneleri ve kaynak kullanımını onaylıyor musun? Tamamlanınca açık projenin yerini bu bölüm alacak.'))return;
  save();
  if(mode!=='none'){
   await audio().resume();
   let buffer,ranges;
   if(mode==='file'){
    buffer=await audio().decodeAudioData(await file.arrayBuffer());
    if(buffer.duration>600)throw Error('Kayıt 10 dakikayı aşamaz.');
    ranges=Producer.split(buffer.getChannelData(0),buffer.sampleRate,items.length)
   }
   for(const [i,s] of obj.scenes.entries()){
    signal.throwIfAborted();
    feedback('Ses hazırlanıyor · '+(i+1)+' / '+items.length);
    if(buffer){
     const [a,b]=ranges[i],chunk=audio().createBuffer(1,b-a,buffer.sampleRate);
     chunk.copyToChannel(buffer.getChannelData(0).subarray(a,b),0);
     s.voice=await asData(new Blob([wav(chunk)],{type:'audio/wav'}))
    }else{
     const cached=items[i].audio;
     s.voice=cached?.mode===mode&&cached.text===s.speech?cached.uri:
      await asData(await post('ses',JSON.stringify({lang:'tr',text:s.speech,engine:mode}),true))
    }
    s.delay=.22;
    const d=await Voice.prepare(s);
    signal.throwIfAborted();
    if(d.empty||d.original>59.7||d.buffer.duration>59.4)throw Error('Sahne '+(i+1)+' için sesi kontrol et. Her parça en fazla 59 saniye olmalı.');
    s.sure=Math.max(2,Math.ceil((d.buffer.duration+.55)*10)/10);
    if(!buffer){items[i].audio={mode,text:s.speech,uri:s.voice};save()}
   }
  }
  signal.throwIfAborted();
  if(duration(obj)>600)throw Error('Bölüm çok uzun. Daha az cümle seç.');
  feedback('Medya hazırlanıyor…');
  await load(obj,signal);el.close();feedback('');
  if(render){$('export').click();await $('start').onclick()}
 }
 $('makeVideo').onclick=()=>run(signal=>produce(true,signal));$('makeDraft').onclick=()=>run(signal=>produce(false,signal));
 $('getSrt').onclick=()=>$('subs').click();
 $('credits').onclick=()=>dl('kaynaklar.txt',new Blob([Producer.credits(p)],{type:'text/plain;charset=utf-8'}))
}
