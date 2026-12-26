'use strict';
const programs=[
 ['Belgesel','Mavi gezegen',()=>demo()],
 ['Kodlama','Python ile ilk program',()=>({...base(),title:'Python ile ilk program',brand:'KOD DEFTERİ',scenes:Lessons.scenes})],
 ['Nasıl yapılır?','3D montaj',()=>howTo()],
 ['Çocuklar için Lehçe','Parkta Lehçe',()=>({...base(),title:'Parkta Lehçe',brand:'MİNİ LEHÇE',volume:19,scenes:Polka.scenes.map(s=>({...s,lang:'pl',delay:.35,voice:voices[s.vurgu]||''}))})]
];
let voices={};
const resource=async(name)=>window.pack?window.pack[name]:await (await fetch(name)).json();
function droneProject(data){
 const scenes=data.project.scenes.map(({groups,...scene})=>({
  ...scene,obj:groups.map(g=>data.pieces[g]).join('')
 }));
 return {...data.project,scenes}
}
function wireExtras(){
 bindMotion();

 if(cap.espeak){$('tts').disabled=false;$('tts').textContent='Ses üret';$('ttsHelp').textContent='eSpeak NG • Türkçe ve Lehçe yerel sentez. Standart sesler ticari amaçla kullanılabilir. Kendi metninin haklarını kontrol et. Sesler mekanik tınılıdır.'}
 if(!window.pack)$('ollama').hidden=false;
 $('language').onchange=e=>{cur().lang=e.target.value;saveSoon()};
 for(let s of Polka.scenes)$('polkaType').add(new Option(s.etiket+' · '+s.baslik,s.vurgu));
 $('polkaType').onchange=e=>{stop();cur().vurgu=e.target.value;thumb(idx);frame();saveSoon()};
 $('stopSolo').onclick=silenceTake;
 $('quickRec').onclick=()=>{document.querySelector('[data-tab=sound]').click();$('record').click()};
 $('backup').onclick=()=>$('save').click();
 async function openPreset(fn){
  if(!confirm('Yeni bölümü açmak için mevcut çalışmayı değiştir? Kaydetmediğin değişiklikler kaybolabilir.'))return;
  try{const b=await fn();await load(b);$('templates').close();document.querySelector('[data-tab=scene]').click();$('scene').scrollTop=0;toast('Proje açıldı • '+p.title)}catch(e){$('templates').close();fail(e)}
 }
 $('tableSample').onclick=()=>openPreset(()=>resource('blender.sahne'));
 $('library').onclick=async()=>{
  stop();$('cards').replaceChildren();$('templates').showModal();
  try{voices=await resource('polski.json')}catch{voices={}}
  function card(title,name,fn,at=0,time=2.9,first=false){
   const b=document.createElement('button'),c=sheet(512,288),src=fn();
   const obj=validate({...src,scenes:[src.scenes[at]]});
   paint(c,obj,time,0);
   b.append(c);let heading=document.createElement('strong');heading.textContent=title;
   let desc=document.createElement('span');desc.textContent=name+' · '+src.scenes.length+' sahne';b.append(heading,desc);
   b.onclick=()=>openPreset(fn);
   if(first)$('cards').prepend(b);else $('cards').append(b)
  }
  programs.forEach(([title,name,fn],i)=>card(title,name,fn,i===3?1:0,i===2?3.4:2.9));
  try{
   const data=await resource('esp32.json');
   card('ESP32 ile mini dron','Düzenlenebilir taslak · Sade 3D',()=>droneProject(data),0,3,true)
  }catch(e){toast('Dron şablonu okunamadı. '+e.message)}
  if(window.privatePreset){
   const {profile,project}=window.privatePreset;
   card(project.title,(profile?'Voicebox · '+profile:'Kendi kaydım')+' · Taslak',()=>project,0,3,true)
  }
  if(!window.pack&&!window.privatePreset)filmCards(await fetch('filmler').then(r=>r.ok?r.json():[]).catch(()=>[]))
 };
 // A finished lesson opens as a project whose scenes are the film's own shots.
 function filmCards(list){
  const make=(tag,text)=>{const el=document.createElement(tag);if(text)el.textContent=text;return el};
  for(const film of list.filter(f=>f.project).slice(0,4).reverse()){
   const b=make('button');
   if(film.cover||film.sheet){const img=make('img');img.alt='';img.src=film.cover||film.sheet;b.append(img)}
   b.append(make('strong',film.title),make('span','Film sahneleri · '+film.scenes.length+' sahne · '+film.id));
   b.onclick=()=>openPreset(async()=>{
    const r=await fetch(film.project);
    if(!r.ok)throw Error('Film projesi okunamadı.');
    return r.json()
   });
   $('cards').prepend(b)
  }
  const newest=list[0];
  if(!newest)return;
  const info=$('original').querySelector('span');
  info.replaceChildren(make('small','BİTMİŞ FİLM · '+newest.scenes.length+' SAHNE'),make('strong',newest.title),newest.label,make('b','Filmi izle →'));
  if(newest.cover||newest.sheet)$('originalThumb').src=newest.cover||newest.sheet
 }
 $('cover').onclick=()=>{stop();$('posterText').value=cur().baslik;drawPoster();$('poster').showModal()};
 $('posterText').oninput=drawPoster;
 $('posterSave').onclick=()=>$('posterFrame').toBlob(b=>dl('kapak.png',b),'image/png');
 $('ollama').onclick=async()=>{
  const el=$('ollama');el.disabled=true;$('noteError').textContent='Yerel modelden taslak bekleniyor…';
  try{
   const r=await scriptFromNotes($('notes').value);
   validate(r);$('notes').value=JSON.stringify(r,null,2);$('noteError').textContent='Taslağı kontrol et. Projen henüz değişmedi.'
  }catch(e){$('noteError').textContent=e.message}
  finally{el.disabled=false}
 };
 $('whisper').onclick=async()=>{
  stop();const s=cur();$('whisper').disabled=true;$('whisper').textContent='Ses yazıya dökülüyor…';
  try{
   const d=await Voice.prepare(s);
   const r=await post('whisper/'+s.lang,wav(d.buffer));
   if(!r.cues.length)throw Error('Konuşma algılanmadı.');
   s.cues=r.cues;saveSoon();if(cur()===s){refreshVoice();editCues()}
  }catch(e){fail(e)}finally{$('whisper').disabled=false;$('whisper').textContent='Whisper ile altyazı çıkar'}
 };
 $('editCues').onclick=editCues;
 $('cueSave').onclick=()=>{
  const rows=[...$('cueRows').children].map(r=>({start:+r.children[0].value,end:+r.children[1].value,text:r.children[2].value.trim()}));
  if(rows.some((c,i)=>!c.text||!Number.isFinite(c.start)||!Number.isFinite(c.end)||c.start<0||c.end<=c.start||c.end+cur().delay>cur().sure+.001||(i&&rows[i-1].end>c.start)))return $('cueError').textContent='Her satıra metin ekle ve sürelerin sahneye sığdığını, çakışmadığını kontrol et.';
  cur().cues=rows;saveSoon();$('subEdit').close()
 }
}
function editCues(){
 $('cueRows').replaceChildren();$('cueError').textContent='';
 for(const c of cur().cues){
  const row=document.createElement('div');row.className='row';
  for(let key of ['start','end','text']){
   let input=document.createElement('input');input.type=key==='text'?'text':'number';if(input.type==='number'){input.step='.01';input.style.width='82px'}
   input.value=c[key];input.setAttribute('aria-label',key);row.append(input)
  }$('cueRows').append(row)
 }
 $('subEdit').showModal()
}
function drawPoster(){
 const c=$('posterFrame'),s=cur(),obj={...p,progress:false,captions:false,fade:false,ratio:'land',scenes:[{...s,baslik:$('posterText').value,kaynak:''}]};
 paint(c,obj,Math.max(.7,locate(p,t)[1]),0)
}
function srtText(obj){
 const fmt=n=>new Date(Math.round(n*1000)).toISOString().slice(11,23).replace('.',',');
 const out=[];
 obj.scenes.forEach((s,i)=>{
  const at=offset(obj,i),cues=s.cues?.length?s.cues.map(c=>({...c,start:c.start+s.delay,end:c.end+s.delay})):[{start:0,end:s.sure,text:s.speech||[s.baslik,s.metin].join('\n')}];
  let prev=0;
  for(let c of cues){
   const a=Math.max(0,c.start,prev),b=Math.min(s.sure,c.end);
   if(a>=b||!c.text.trim())continue;
   out.push([out.length+1,fmt(at+a)+' --> '+fmt(at+b),c.text.trim(),''].join('\n'));prev=b
  }
 });return out.join('\n')
}

function syncMotion(){
 const s=cur();
 $('dubbing').textContent=(s.lang==='pl'?'Türkçe':'Lehçe')+' sürüme geç';
 $('physics').hidden=s.tip!=='physics';
 for(let k of ['gravity','elastic','balls'])$(k).value=s[k];
 if(s.tip!=='model')return;
 $('section').value=s.section;$('plane').value=s.plane;$('plane').disabled=!s.section;
 $('linear').value=s.linear?'linear':'smooth';
 const list=$('keyList');list.replaceChildren(new Option('Yeni kare','-1'));
 s.keys.forEach((v,i)=>list.add(new Option('%'+Math.round(v.at*100)+' · '+fmt(s.sure*v.at)+' sn',i)));
 selectPose()
}
function selectPose(){
 const s=cur(),i=+$('keyList').value;
 const at=clip((t-offset(p,idx))/s.sure);
 const k=s.keys[i]||{...Motion.pose(s,at),at};
 $('keyAt').value=Math.round(k.at*100);$('keyDelete').disabled=i<0;
 for(let f of ['x','y','yaw','zoom'])$('key'+f).value=Math.round(k[f])
}
function bindMotion(){
 for(let k of ['section','plane','gravity','elastic','balls','linear'])$(k).oninput=()=>{
  stop();const el=$(k);
  cur()[k]=k==='section'?el.value:k==='linear'?el.value==='linear':clip(+el.value,+el.min,+el.max);
  $('plane').disabled=!cur().section;thumb(idx);frame();saveSoon()
 };
 $('keyList').onchange=()=>{
  stop();const k=cur().keys[+$('keyList').value];
  if(k)t=offset(p,idx)+Math.min(cur().sure-.0001,k.at*cur().sure);
  selectPose();frame()
 };
 $('keySave').onclick=()=>{
  stop();const s=cur(),i=+$('keyList').value,at=clip(+$('keyAt').value/100);
  if(i<0&&s.keys.length>=64)return toast('En fazla 64 anahtar kare.');
  const point={at};for(let k of ['x','y','yaw','zoom'])point[k]=+$('key'+k).value;
  s.keys=Motion.read([...s.keys.filter((_,n)=>n!==i),point]);
  t=offset(p,idx)+Math.min(s.sure-.0001,at*s.sure);
  syncMotion();apply3()
 };
 $('keyDelete').onclick=()=>{
  cur().keys=cur().keys.filter((_,i)=>i!==+$('keyList').value);syncMotion();apply3()
 };
 $('dubbing').onclick=()=>{
  stop();const lang=cur().lang==='pl'?'tr':'pl';
  if(!confirm('Tüm sahnelerde ses, süre ve altyazı sürümünü değiştir? Önceki sürüm projede korunur. Görseller ve ekrandaki yazılar ortak kalır.'))return;
  for(const s of p.scenes)if(s.lang!==lang){
   const old=Voice.track(s),next=s.other||Voice.track({lang,sure:s.sure,speech:lang==='tr'&&s.tip==='polka'?s.metin:''});
   Object.assign(s,next,{other:old})
  }
  t=offset(p,idx);setup();saveSoon()
 }
}

// Keep both drafts in the browser. Closing the dialog pauses playback without losing copy edits.
function bindPublication(){
 const dialog=$('release');
 $('originalThumb').src=window.pack?window.pack.poster:'esp32-preview.jpg';
 function pause(frame){frame.contentDocument?.querySelector('video')?.pause()}
 async function open(official){
  stop();
  try{
   const template=window.pack?window.pack.yayin:await (await fetch('yayin.html')).text();
   // Before the Film screen has been opened, prefer the newest finished lesson in output/ to the public sample.
   const list=window.pack||window.privatePreset?[]:await fetch('filmler').then(r=>r.ok?r.json():[]).catch(()=>[]);
   const example=window.filmEdition||window.privatePreset?.publication||list[0]||await resource('esp32-yayin.json');
   let elapsed=0;
   const scenes=p.scenes.map(s=>{
    const row=[elapsed,String(s.baslik||s.etiket||'Sahne').replace(/\s+/g,' ')];
    elapsed+=s.sure;return row
   });
   const project={title:p.title,label:'Açık proje',scenes,duration:elapsed};
   // A project opened from a finished film keeps that film's YouTube texts. Older ones find it by the episode's name.
   let texts=p.publication;
   const made=!texts&&list.find(f=>f.name&&f.name===p.title);
   if(made){texts=p.publication={title:made.title,description:made.description,tags:made.tags,comment:made.comment,footer:made.footer};saveSoon()}
   if(texts?.title)project.title=texts.title;
   if(!texts&&p.title.startsWith('ESP32')&&p.scenes.length===example.scenes.length)texts=example;
   if(texts)Object.assign(project,{description:texts.description,tags:texts.tags,comment:texts.comment,footer:texts.footer});
   // The Shorts are cut from the finished film this project came from.
   const film=list.find(f=>f.id&&f.id===p.folder)||made;
   if(film?.shorts?.length)project.shorts=film.shorts;
   // Offer the project's MP4 only while it still matches the edit it was made from.
   const own=p.video&&p.video.sig===projectSig()?p.video:null;
   if(own)Object.assign(project,{video:own.src,filename:own.filename,cover:own.cover,label:'Açık proje · '+own.label});
   const data=official?example:project;
   $('currentTab').hidden=!$('film').hidden;
   $('officialTab').textContent=window.privatePreset?'Bitmiş video':/^output\//.test(example.video)?'Bitmiş film':'Orijinal 3D';
   $('releaseHint').hidden=official||!!own||!!window.pack;
   const dest=official?$('officialFrame'):$('currentFrame');
   const json=JSON.stringify(data).replace(/</g,'\\u003c');
   if(dest.sourceData!==json){
    if(dest.sourceData&&!confirm('Proje değişti. Yayın metinlerini yeni projeyle değiştirmek istiyor musun?'))return;
    dest.srcdoc=template.replace('type="application/json">{}<\/script>',()=> 'type="application/json">'+json+'<\/script>');
    dest.sourceData=json
   }
   for(const name of ['current','official']){
    const frame=$(name+'Frame');frame.hidden=frame!==dest;
    if(frame.hidden)pause(frame);
    $(name+'Tab').setAttribute('aria-pressed',String(frame===dest))
   }
   if($('templates').open)$('templates').close();
   if(!dialog.open)dialog.showModal()
  }catch(e){toast('Yayın hazırlığı açılamadı. '+e.message)}
 }
 dialog.addEventListener('close',()=>{pause($('officialFrame'));pause($('currentFrame'))});
 $('releaseExport').onclick=()=>{dialog.close();$('export').click()};
 $('officialTab').onclick=()=>open(true);
 $('publish').onclick=$('currentTab').onclick=()=>open(false)
}
