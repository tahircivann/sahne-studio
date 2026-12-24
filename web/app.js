'use strict';
const $=id=>document.getElementById(id);
const paths={folder:'M3 19V5H9L11 7H21V19Z',wand:'M3 21L15 9M6 17L8 19M13 3V7M11 5H15M19 11V17M16 14H22M6 6V12M3 9H9',download:'M12 3V15M7 10L12 15L17 10M4 16V21H20V16',upload:'M12 15V3M7 8L12 3L17 8M4 16V21H20V16',mic:'M9 5Q12 1 15 5V12Q12 16 9 12ZM5 11Q5 18 12 18T19 11M12 18V22',plus:'M4 12H20M12 4V20',small:'M4 12H20',copy:'M8 8H20V20H8ZM4 16V4H16',full:'M3 9V3H9M15 3H21V9M3 15V21H9M15 21H21V15',prev:'M5 5V19M19 5L8 12L19 19Z',next:'M19 5V19M5 5L16 12L5 19Z',play:'M7 4L20 12L7 20Z',pause:'M8 5V19M16 5V19',vol:'M3 9H7L12 5V19L7 15H3ZM16 8Q20 12 16 16M19 5Q25 12 19 19',mute:'M3 9H7L12 5V19L7 15H3ZM16 9L22 15M22 9L16 15',up:'M5 15L12 8L19 15',down:'M5 9L12 16L19 9',trash:'M3 6H21M6 6L7 21H17L18 6M9 6V3H15V6M10 10V17M14 10V17',photo:'M3 4H21V20H3ZM4 17L10 11L14 15L17 12L21 16M16 8H16.1'};
function icon(el,name){
 el.querySelector('svg')?.remove();el.classList.toggle('only',!el.textContent.trim());
 el.insertAdjacentHTML('afterbegin','<svg width="16" height="16" viewBox="0 0 24 24" fill="'+(name==='play'?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[name]+'"/></svg>')
}
document.querySelectorAll('[data-ico]').forEach(x=>icon(x,x.dataset.ico));
const empty=()=>({...Model3D.defaults(),...Voice.settings({}),gravity:9.81,elastic:76,balls:6,code:'',result:'',lang:'tr',tip:'type',baslik:'Yeni sahne',etiket:'BÖLÜM',sure:5,metin:'',deger:50,ikinci:80,kaynak:'',vurgu:'',speech:'',voice:'',pic:'',crop:false});
const base=()=>({version:2,duck:true,title:'Yeni proje',brand:'İZİNİ SÜR',color:'deniz',captions:true,progress:true,fade:true,ratio:'land',music:'tema',custom:'',volume:32,scenes:[empty()]});
const demo=()=>({...base(),title:'Mavi gezegen',scenes:[
 {tip:'globe',etiket:'BİLİM  /  DÜNYA',baslik:'Dünya’nın ne kadarı su?',metin:'İki farklı oran duyabilirsin. İkisi de doğru, çünkü farklı şeyleri ölçüyorlar.',sure:5.5,kaynak:'Harita • Natural Earth',speech:'Dünyanın ne kadarı su? Buna iki farklı yanıt duyabilirsin.'},
 {tip:'ring',etiket:'01   /   YÜZEY ALANI',baslik:'Okyanusların kapladığı alan',metin:'Dünya yüzeyinin yaklaşık yüzde 71’i okyanuslarla kaplı.',deger:71,vurgu:'YÜZEYİN',sure:4.5,kaynak:'Kaynak • NASA, Earth Facts',speech:'Dünya yüzeyinin yaklaşık yüzde yetmiş biri okyanuslarla kaplı.'},
 {tip:'ring',etiket:'02   /   SU MİKTARI',baslik:'Suyun çoğu nerede?',metin:'Gezegendeki suyun yaklaşık yüzde 97’si okyanuslarda bulunuyor.',deger:97,vurgu:'SUYUN',sure:5,kaynak:'Kaynak • NOAA, How much water is in the ocean?',speech:'Dünyadaki suyun ise yaklaşık yüzde doksan yedisi okyanuslarda bulunuyor.'},
 {tip:'compare',etiket:'03   /   KARŞILAŞTIRMA',baslik:'Fark, soruda gizli.',metin:'İlk oran yüzey alanını, ikincisi toplam su miktarını esas alıyor.',deger:71,ikinci:97,sure:4.5,kaynak:'Kaynak • NASA ve NOAA',speech:'İlk oran yüzey alanını, ikincisi toplam su miktarını esas alıyor.'},
 {tip:'globe',etiket:'BİR SONRAKİ HABERDE',baslik:'Neyin yüzdesi?',metin:'Bir oran gördüğünde önce hangi bütünden söz edildiğine bak.',sure:4.5,kaynak:'Harita • Natural Earth',speech:'Bir oran gördüğünde önce şunu sor. Neyin yüzdesi?'}
].map(x=>({...empty(),...x}))});
const howTo=()=>({...base(),title:'Cıvata montajı',brand:'ATÖLYE',fade:false,scenes:[
 {hareket:'explode',baslik:'Bir cıvata nasıl takılır?',etiket:'3D  /  MONTAJ',metin:'İki plakayı birleştirmek için bir cıvata, bir düz pul ve bir somun kullanacağız.',aci:25,donus:38,sure:4},
 {hareket:'align',baslik:'Delikleri hizala',etiket:'ADIM 01  /  HAZIRLIK',metin:'Plakaları üst üste getir. İki deliğin merkezini aynı eksende tut.',aci:36,egim:48,donus:-24,sure:3.7},
 {hareket:'bolt',baslik:'Cıvatayı geçir',etiket:'ADIM 02  /  CİVATA',metin:'Cıvatayı alttan geçir. Başının alt plakaya tam oturduğunu kontrol et.',aci:21,egim:-16,donus:26,sure:4},
 {hareket:'washer',baslik:'Düz pulu tak',etiket:'ADIM 03  /  PUL',metin:'Pulu dişli ucun üzerinden kaydır. Üst plakaya düz otursun.',aci:36,egim:22,donus:-28,sure:3.7},
 {hareket:'nut',baslik:'Somunu tak',etiket:'ADIM 04  /  SOMUN',metin:'Standart sağ dişte somunu üstten bakınca saat yönünde çevir. İlk turlarda zorlanırsa geri al.',aci:18,egim:29,donus:9,sure:5},
 {hareket:'turn',baslik:'Bağlantıyı kontrol et',etiket:'SON KONTROL',metin:'Pulun düz oturduğuna bak. Son sıkmada parçanın üreticisinin belirttiği torku kullan.',aci:28,egim:19,donus:98,sure:4.6}
].map(x=>({...empty(),tip:'model',kaynak:'Temsili montaj  •  Ölçeksiz',...x}))});
let p=howTo(),idx=0,t=0,db,saveTimer,toastTime,ac,mix,muted=false,playing=false,anim,zoom=1,cap={},busy=false,recorder;
const cur=()=>p.scenes[idx],total=()=>duration(p),clocks=x=>String(Math.floor(x/60)).padStart(2,'0')+':'+String(Math.floor(x%60)).padStart(2,'0');
const fmtTime=x=>clocks(x)+'.'+Math.floor(x%1*10);
function toast(text){$('toast').hidden=false;$('toast').textContent=text;clearTimeout(toastTime);toastTime=setTimeout(()=>$('toast').hidden=true,4200)}
function fail(e){toast(e.message||String(e))}
function dl(file,blob){let a=document.createElement('a');a.download=file;a.href=URL.createObjectURL(blob);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000)}
function saveSoon(){
 $('state').textContent='Kaydediliyor…';clearTimeout(saveTimer);
 saveTimer=setTimeout(saveNow,360)
}
function saveNow(){
 clearTimeout(saveTimer);
 try{const tx=db.transaction('plans','readwrite');tx.objectStore('plans').put(p,'last');tx.oncomplete=()=>$('state').textContent='✓  Yerel kayıt';tx.onabort=()=>$('state').textContent='Kaydedilemedi · Dosya indir'}catch{$('state').textContent='Proje menüsünden indir'}
}
window.addEventListener('pagehide',saveNow);
function loadDb(){return new Promise(ok=>{
 const op=indexedDB.open(window.privatePreset?.storage||'Sahne',1);op.onupgradeneeded=()=>op.result.createObjectStore('plans');
 op.onerror=()=>ok();op.onsuccess=()=>{db=op.result;let r=db.transaction('plans').objectStore('plans').get('last');r.onsuccess=()=>ok(r.result);r.onerror=()=>ok()}
})}
function validate(obj){
 let b=base(),a=obj.scenes||obj.sahneler;
 if(!Array.isArray(a)||!a.length||a.length>80)throw Error('1–80 sahne gir.');
 const str=(s,n)=>String(s??'').slice(0,n);
 b.title=str(obj.title||'Yeni video',64);b.brand=str(obj.brand||obj.kanal||'İZİNİ SÜR',29);
 if(Object.hasOwn(colors,obj.color))b.color=obj.color;
 for(let k of ['captions','fade','progress'])if(typeof obj[k]==='boolean')b[k]=obj[k];
 if(obj.render)b.render={resolution:[720,1080,2160].includes(obj.render.resolution)?obj.render.resolution:1080,fps:obj.render.fps===60?60:30};
 b.duck=obj.duck!==false;b.ratio=obj.ratio==='tall'?'tall':'land';b.volume=clip(Number(obj.volume??32)||0,0,100);
 b.custom=typeof obj.custom==='string'&&obj.custom.startsWith('data:audio/')?obj.custom:'';
 b.music=['none','tema','custom'].includes(obj.music)?obj.music:'tema';
 // A recording used to keep the scene's sound setting, off in generated projects, so it stayed as quiet as
 // the microphone. Recordings of a project saved before then get "Otomatik ses düzenleme" once.
 const levelled=obj.levelled===true;b.levelled=true;
 b.scenes=a.map((s,i)=>{
  if(!s||typeof s.baslik!=='string'||!Number.isFinite(s.sure)||s.sure<1||s.sure>60)throw Error('Sahne '+(i+1)+' için başlık ve 1–60 sn arası süre gerekli.');
  let o={...empty(),...Model3D.readProps(s),...Voice.settings(s),lang:s.lang==='pl'||(!s.lang&&s.tip==='polka')?'pl':'tr',code:str(s.code,850),result:str(s.result,82)};o.tip=Object.hasOwn(names,s.tip)?s.tip:s.tip==='arsiv'?'date':'type';
  for(let [k,n] of Object.entries({baslik:78,etiket:44,metin:176,kaynak:85,speech:380,vurgu:32}))o[k]=str(s[k],n);
  for(let k of ['deger','ikinci'])o[k]=clip(Number(s[k]??50)||0,0,100);
  if(s.other&&typeof s.other==='object')o.other=Voice.track(s.other);
  for(const [k,l,h] of [['gravity',.1,30],['elastic',0,98],['balls',1,18]])if(Number.isFinite(s[k]))o[k]=clip(s[k],l,h);
  if(Stock.permitted(s.pic)){
   o.pic=s.pic;o.stock=Stock.metadata(s.stock);
   if(o.stock)o.stock.video=s.pic.startsWith('data:video/')
  }
  if(/^data:audio\//.test(s.voice))o.voice=s.voice;
  if(!levelled&&s.enhance===false&&/^data:audio\/(webm|ogg|mp4)/.test(o.voice))o.enhance=true;
  o.reference=Producer.citation(s.reference);o.comparison=Producer.citation(s.comparison);o.sure=s.sure;o.crop=!!s.crop;return o
 });
 // The YouTube texts of the finished film this project was made from.
 const pub=obj.publication;
 // The folder in output/ that keeps the user's own recordings of this project, in takes/.
 if(typeof obj.folder==='string'&&/^[\w-][\w.-]{0,95}$/.test(obj.folder))b.folder=obj.folder;
 if(pub&&typeof pub==='object')b.publication={title:str(pub.title,100),description:str(pub.description,5000),tags:str(pub.tags,500),comment:str(pub.comment,10000),footer:str(pub.footer,5000)};
 // The MP4 made from exactly this edit: a finished film or the last export.
 const v=obj.video;
 if(!window.pack&&v&&typeof v.src==='string'&&/^(output\/[\w.%-]+\/bolum\.mp4|Sahne-\d{8}-\d{6}-[a-f0-9]{5}\.mp4)$/.test(v.src)){
  b.video={src:v.src,filename:str(v.filename,120),label:str(v.label,40),cover:/^output\/[\w.%-]+\/kapak\.jpg$/.test(v.cover)?v.cover:'',sig:str(v.sig,16)||fingerprint(b)}
 }
 return b
}
// Changes with any edit to the scenes, sound or look. Long media strings count by length and tail.
function fingerprint(obj){
 const text=JSON.stringify(obj,(k,v)=>['video','publication','levelled','folder'].includes(k)?undefined:typeof v==='string'&&v.length>256?v.length+':'+v.slice(-64):v);
 let h=2166136261;
 for(let i=0;i<text.length;i++){h^=text.charCodeAt(i);h=Math.imul(h,16777619)}
 return (h>>>0).toString(36)
}
// The open project's fingerprint as it will load next time: a reload must not break the link to its MP4.
function projectSig(){try{return fingerprint(validate(p))}catch{return ''}}
async function readImages(obj,signal){
 const ready=new Map();
 for(let s of obj.scenes)if(s.pic&&!ready.has(s.pic)){ready.set(s.pic,await Stock.decode(s.pic))}
 signal?.throwIfAborted();images.clear();for(const [k,v] of ready)images.set(k,v)
}
async function load(obj,signal){
 stop();let b=validate(obj);await readImages(b,signal);p=b;idx=0;t=0;buffers.clear();
 const settings=p.render||{resolution:1080,fps:30};
 $('resolution').value=window.pack?Math.min(settings.resolution,1080):settings.resolution;
 $('fps').value=window.pack?30:settings.fps;
 $('timelineFps').textContent=$('fps').value+' fps';
 setup();saveNow()
}
let thumbs=[];
function thumb(i){
 const s=p.scenes[i],c=thumbs[i];c.width=p.ratio==='land'?256:144;c.height=p.ratio==='land'?144:256;
 paint(c,p,Math.min(s.sure*.65,2.4),i);
 let node=$('items').children[i];node.querySelector('span').textContent=s.baslik||'Başlıksız';
 node.querySelector('em').textContent=String(i+1).padStart(2,'0')+'   /   '+fmt(s.sure)+' sn';
 const el=$('blocks').children[i];el.style.width=(100*s.sure/total())+'%';el.querySelector('span').textContent=s.baslik;let copy=el.firstChild;copy.width=c.width;copy.height=c.height;copy.getContext('2d').drawImage(c,0,0)
}
function build(){
 $('items').replaceChildren();$('blocks').replaceChildren();thumbs=[];
 p.scenes.forEach((s,i)=>{
  let button=document.createElement('button'),c=sheet(256,144);thumbs.push(c);
  button.append(c);button.insertAdjacentHTML('beforeend','<div><span></span><em></em></div>');button.onclick=()=>jump(i);$('items').append(button);
  let b=document.createElement('div');b.append(sheet(256,144),document.createElement('span'));$('blocks').append(b);thumb(i)
 });$('count').textContent=p.scenes.length;timeline()
}
function timeline(){
 $('track').style.width=100*zoom+'%';$('ruler').replaceChildren();
 const step=Math.max(1,Math.ceil(total()/($('track').clientWidth/91)));
 for(let j=0;j<total()-step*.28;j+=step){let l=document.createElement('span');l.style.left=100*j/total()+'%';l.textContent=clocks(j);$('ruler').append(l)}
 p.scenes.forEach((s,i)=>{$('blocks').children[i].style.width=100*s.sure/total()+'%'});
 $('length').textContent=fmt(total())+' sn';$('end').textContent=' / '+fmtTime(total());
 waveform()
}
const sliders3=['aci','egim','donus','yakin','ayrim'];
function sync3(){
 const s=cur(),isModel=s.tip==='model';
 $('modelUI').hidden=!isModel;$('picture').parentElement.hidden=isModel;
 $('frame').classList.toggle('orbit',isModel);
 if(!isModel)return;
 $('cropLine').hidden=true;
 const custom=!!s.obj;
 const parts=custom?Model3D.parseObj(s.obj).map(a=>a.name):['Cıvata','Alt plaka','Üst plaka','Düz pul','Somun'];
 $('objStatus').textContent=custom?'OBJ · '+parts.length+' parça':'Cıvata seti · 5 parça';
 $('resetObj').disabled=!custom;
 $('axisRow').hidden=!custom||s.parca<0||s.parca>=parts.length||s.hareket==='turn';$('eksen').value=s.eksen;
 $('hareket').replaceChildren();$('parca').replaceChildren(new Option('Vurgu yok','-1'));
 for(let [k,v] of Object.entries(Model3D.actions))if(!custom||Model3D.common.includes(k))$('hareket').add(new Option(v,k));
 parts.forEach((v,i)=>$('parca').add(new Option(v,i)));
 $('hareket').value=s.hareket;$('parca').value=s.parca<parts.length?s.parca:-1;$('rehber').checked=s.rehber;
 const common=Model3D.common.includes(s.hareket);
 $('focusRow').hidden=!common;$('gapRow').hidden=!common||s.hareket==='turn';
 show3()
}
function show3(){for(let k of sliders3){$(k).value=cur()[k];$(k+'V').textContent=cur()[k]+(['ayrim','yakin'].includes(k)?'%':'°')}}
function apply3(){stop();show3();thumb(idx);frame();saveSoon()}
for(let k of [...sliders3,'parca','hareket','rehber','eksen'])$(k).oninput=()=>{
 cur()[k]=(k==='hareket'||k==='eksen')?$(k).value:k==='rehber'?$(k).checked:+$(k).value;
 if(k==='hareket'||k==='parca')sync3();apply3()
};
$('resetCamera').onclick=()=>{for(const k of sliders3)cur()[k]=Model3D.defaults()[k];apply3()};
$('objLoad').onclick=()=>$('objFile').click();
$('objFile').onchange=async e=>{
 const f=e.target.files[0];if(!f)return;
 try{
  stop();const s=cur();
  const raw=await MeshIO.read(e.target.files),parts=Model3D.parseObj(raw);
  if(s!==cur())return;
  s.obj=raw;s.eksen='all';s.hareket=parts.length>1?'explode':'turn';s.parca=-1;sync3();apply3();
  toast(parts.length+' parça yüklendi. Malzemeler otomatik renklendirildi.')
 }catch(err){fail(err)}
 e.target.value=''
};
$('resetObj').onclick=()=>{Object.assign(cur(),Model3D.defaults());sync3();apply3()};
let drag3;
$('frame').onpointerdown=e=>{
 if(cur().tip!=='model'||e.button!==0)return;
 stop();$('frame').setPointerCapture(e.pointerId);drag3=[e.clientX,e.clientY,cur().aci,cur().egim]
};
$('frame').onpointermove=e=>{
 if(!drag3||!$('frame').hasPointerCapture(e.pointerId))return;
 let [x,y,a,b]=drag3;
 cur().aci=Math.round(((a+(e.clientX-x)*.55+540)%360+360)%360-180);
 cur().egim=clip(Math.round(b+(e.clientY-y)*.38),-70,80);show3();frame()
};
$('frame').onlostpointercapture=()=>{if(drag3){drag3=null;apply3()}};
const allFields=['code','result','baslik','metin','etiket','kaynak','sure','tip','deger','ikinci','vurgu','speech','crop'];
function sync(){
 const s=cur();
 $('focusName').textContent='Sahne '+String(idx+1).padStart(2,'0');
 for(let k of allFields){if(k==='crop')$(k).checked=s[k];else $(k).value=s[k]}
 $('number1').hidden=!['ring','compare'].includes(s.tip);$('number2').hidden=s.tip!=='compare';$('emphasis').hidden=!['ring','date','type','quote'].includes(s.tip);
 $('up').disabled=idx===0;$('down').disabled=idx===p.scenes.length-1;$('remove').disabled=p.scenes.length<2;
 $('noPic').hidden=$('cropLine').hidden=!s.pic;
 sync3();syncMotion();
 $('polkaPanel').hidden=s.tip!=='polka';$('polkaType').value=s.vurgu;
 $('codePanel').hidden=s.tip!=='code';
 if(['polka','code','physics','film'].includes(s.tip)){$('picture').parentElement.hidden=true;$('cropLine').hidden=true}
 // Titles and captions of a film shot are part of the rendered picture.
 for(const id of ['etiket','metin','kaynak'])$(id).parentElement.hidden=s.tip==='film';
 $('filmHint').hidden=s.tip!=='film';
 $('delSound').hidden=!s.voice;$('voiceInfo').textContent=s.voice?'Ses bağlı. Metni değiştirirsen sesi yeniden kaydet.':'Kayıt veya dosya ekleyince sahne süresi sese göre ayarlanır.';
 const credit=$('mediaCredit');credit.replaceChildren();credit.hidden=!s.pic||$('picture').parentElement.hidden;
 if(!credit.hidden){
  if(s.stock)credit.append(webLink(s.stock.artist,s.stock.source),webLink(s.stock.license,s.stock.terms));
  if(s.pic.startsWith('data:video/'))credit.append(' Sessiz klip · döngü')
 }
 refreshVoice();
 for(const id of ['items','blocks'])Array.from($(id).children).forEach((el,j)=>el.classList.toggle('active',j===idx))
}
function frame(){
 Stock.follow(p,t,playing);paint($('frame'),p,t);$('elapsed').textContent=fmtTime(t);$('needle').style.left=100*clip(t/total())+'%';
 let i=locate(p,t)[0];if(i!==idx){idx=i;sync()}
}
function jump(i){stop();idx=clip(i,0,p.scenes.length-1);t=offset(p,idx)+Math.min(.8,cur().sure*.42);sync();frame()}
const globalFields=['brand','title','ratio','music','volume','color','captions','fade','progress'];
function setup(){
 let v=p.ratio==='tall';$('frame').width=v?720:1280;$('frame').height=v?1280:720;$('frame').style.aspectRatio=v?'9/16':'16/9';
 for(let k of globalFields){let el=$(k);if(el.type==='checkbox')el.checked=p[k];else el.value=p[k]}
 $('level').textContent='%'+p.volume;build();sync();frame()
}
for(let [k,v] of Object.entries(names))$('tip').add(new Option(v,k));
for(let k of allFields){
 const el=$(k);el[el.type==='number'?'onchange':'oninput']=()=>{
  stop();let s=cur(),v=el.type==='checkbox'?el.checked:el.value;
  if(el.type==='number'){v=clip(Number(v),+el.min,+el.max);if(k==='sure')v=Math.round(v*10)/10;el.value=v}
  s[k]=v;
  if(k==='sure'){timeline();t=offset(p,idx)+Math.min(.8,s.sure*.42)}
  if(k==='tip'){
   if(v==='polka'&&!Polka.scenes.some(a=>a.vurgu===s.vurgu)){s.vurgu='hello';s.lang='pl'}
   if(v==='physics'&&s.baslik==='Yeni sahne')s.baslik='Top neden daha az yükselir?';
   if(v==='code'&&!s.code)s.code='print("Merhaba!")';
   sync()
  }thumb(idx);frame();saveSoon()
 }
}
for(let k of globalFields)$(k).oninput=()=>{
 stop();let el=$(k);p[k]=el.type==='checkbox'?el.checked:k==='volume'?+el.value:el.value;
 if(k==='music'&&p.music==='custom'&&!p.custom){p.music='none';el.value='none';$('musicFile').click()}
 if(k==='volume'){$('level').textContent='%'+p.volume;waveform()}else if(k!=='title')setup();saveSoon()
}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('[data-tab]').forEach(el=>el.classList.toggle('on',b===el));
 document.querySelectorAll('.tab').forEach(el=>el.hidden=el.id!==b.dataset.tab)
});
function insert(s){
 if(p.scenes.length>=80)return toast('En fazla 80 sahne.');
 p.scenes.splice(idx+1,0,s);build();jump(idx+1);saveSoon();$('items').children[idx].scrollIntoView({block:'nearest'})
}
$('add').onclick=()=>insert(empty());$('duplicate').onclick=()=>insert({...cur()});
$('remove').onclick=()=>{if(p.scenes.length===1||!confirm('Seçili sahne silinsin mi?'))return;p.scenes.splice(idx,1);build();jump(idx);saveSoon()};
for(let k of ['up','down'])$(k).onclick=()=>{let d=idx+(k==='up'?-1:1);[p.scenes[idx],p.scenes[d]]=[p.scenes[d],p.scenes[idx]];build();jump(d);saveSoon()};
$('more').onclick=()=>{zoom=clip(zoom+.5,1,6);timeline()};$('less').onclick=()=>{zoom=clip(zoom-.5,1,6);timeline()};
function scrub(e){stop();const r=$('track').getBoundingClientRect();t=clip((e.clientX-r.left)/r.width)*total();frame()}
$('track').onpointerdown=e=>{$('track').setPointerCapture(e.pointerId);scrub(e)};$('track').onpointermove=e=>{if($('track').hasPointerCapture(e.pointerId))scrub(e)};
$('prev').onclick=()=>jump(idx-1);$('next').onclick=()=>jump(idx+1);
$('fs').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('frame').requestFullscreen();
$('project').onclick=()=>{stop();$('menu').showModal()};
$('draft').onclick=()=>{stop();$('writer').showModal()};
document.querySelectorAll('[data-close]').forEach(el=>el.onclick=()=>el.closest('dialog').close());
$('save').onclick=()=>dl(p.title+'.sahne',new Blob([JSON.stringify(p)],{type:'application/json'}));
$('load').onclick=()=>$('dataFile').click();
for(let k of ['sample','sample3','new'])$(k).onclick=async()=>{if(confirm('Mevcut çalışma değişecek. Devam edilsin mi?')){await load(k==='new'?base():k==='sample3'?howTo():demo());$('menu').close()}};
$('dataFile').onchange=async e=>{try{let f=e.target.files[0];if(f&&confirm('Açık proje bu dosyayla değiştirilsin mi?')){await load(JSON.parse(await f.text()));$('menu').close()}}catch(err){$('last').textContent=err.message}e.target.value=''};
$('prompt').onclick=async()=>{
 const command='Türkçe video editörü olarak sadece verdiğim notlardan 4–6 sahne hazırla. Bilinmeyen bilgiyi uydurma. Sahne başına kısa bir başlık, en fazla 120 karakterlik açıklama ve 1-60 saniye arası süre seç. Şablonlar type, globe, date, quote, ring, compare ve model. model şablonu yalnız iki plakayı birleştiren cıvata seti içindir. Bu sette hareket sırası explode, align, bolt, washer, nut ve turn. ring ve compare için 0–100 arası deger, compare için ikinci, tarih için vurgu kullan. Yalnız geçerli JSON döndür. Örnek '+JSON.stringify({title:'Bölüm',scenes:[empty()]})+' Konu ve notlarım:';
 try{await navigator.clipboard.writeText(command);$('noteError').textContent='Komut kopyalandı.'}catch{prompt('Komutu kopyala',command)}
};
$('create').onclick=async()=>{
 let raw=$('notes').value.trim().replace(/^```(json)?/i,'').replace(/```$/,'').trim();if(!raw)return;
 try{
  let b;if(raw[0]==='{')b=JSON.parse(raw);
  else{
   let a=raw.split(/\n\s*\n/).map((chunk,i)=>{
    const [baslik,...lines]=chunk.trim().split('\n'),metin=lines.join(' ');
    if(baslik.length>78||metin.length>176)throw Error('Paragraf '+(i+1)+' çok uzun. Başlık 78, metin 176 karakter olabilir.');
    return {...empty(),baslik,metin,sure:Math.max(3,Math.ceil(chunk.split(/\s+/).length/2.5))};
   });b={title:a[0].baslik,scenes:a}
  }
  if(confirm('Çalışmayı yeni taslakla değiştir?')){await load(b);$('writer').close()}
 }catch(e){$('noteError').textContent=e.message}
};
$('subs').onclick=()=>dl('altyazi.srt',new Blob([srtText(p)],{type:'text/plain;charset=utf-8'}));
const buffers=new Map();
function audio(){return ac??=new AudioContext()}
async function decode(path){
 if(!buffers.has(path)){
  let uri=path==='tema.mp3'&&window.pack?window.pack.theme:path;
  const a=uri.startsWith('data:')?Uint8Array.from(atob(uri.split(',').pop()),c=>c.charCodeAt(0)).buffer:await (await fetch(uri)).arrayBuffer();
  buffers.set(path,await audio().decodeAudioData(a))
 }
 return buffers.get(path)
}
function asData(file){return new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=no;reader.readAsDataURL(file)})}
function attach(button,input,action){
 $(button).onclick=()=>{stop();$(input).click()};
 $(input).onchange=async e=>{try{let file=e.target.files[0];if(file){if(file.size>35*1024*1024)throw Error('En fazla 35 MB dosya seç.');await action(file);saveSoon()}}catch(err){fail(err)}e.target.value=''}
}
attach('picture','imageFile',async f=>{
 const scene=cur();
 let data=await asData(f),im=await Stock.decode(data);
 if(!im.cover){
  const scale=Math.min(1,2048/Math.max(im.width,im.height)),c=sheet(im.width*scale,im.height*scale);
  c.getContext('2d').drawImage(im,0,0,c.width,c.height);data=c.toDataURL('image/webp',.94);im=c
 }
 if(!p.scenes.includes(scene))return;
 scene.pic=data;scene.stock=null;images.set(data,im);thumb(p.scenes.indexOf(scene));sync();frame()
});
$('noPic').onclick=()=>{stop();cur().pic='';cur().stock=null;thumb(idx);sync();frame();saveSoon()};
async function setVoice(s,f,own=true){
 let url=await asData(f),buf=await decode(url);
 if(buf.duration>59.7)throw Error('Bir sahne için en fazla 59,7 saniyelik kayıt seç.');
 // Generated narration arrives levelled and has the cleanup off. A new recording or file needs it.
 Object.assign(s,{voice:url,inV:0,outV:0,delay:0,cues:[],enhance:true});await fitVoice(s);
 if(own)await keepTake(s,f,url)
}
// In the browser the whole project is one saved record, so opening another project used to take the
// recordings with it. The local server also keeps each take as a file in output/<folder>/takes/.
async function projectFolder(){
 if(p.folder)return p.folder;
 const films=await fetch('filmler').then(r=>r.ok?r.json():[]).catch(()=>[]);
 const film=films.find(f=>(f.name&&f.name===p.title)||(f.heading&&f.heading===p.title)||(p.publication?.title&&f.title===p.publication.title)||
  (p.video?.src||'').startsWith('output/'+encodeURIComponent(f.id)+'/'));
 const slug=p.title.toLocaleLowerCase('tr').replace(/ı/g,'i').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,40);
 return p.folder=film?film.id:'proje-'+(slug||'kayit')+'-'+Math.random().toString(36).slice(2,6)
}
async function keepTake(s,f,url){
 if(!cap.takes||window.pack)return;
 try{
  const folder=await projectFolder(),i=p.scenes.indexOf(s);if(i<0)return;
  const r=await fetch('/kayit/'+encodeURIComponent(folder)+'/'+i,{method:'POST',body:f,
   headers:{'X-Sahne':'1','Content-Type':f.type||url.slice(5,url.indexOf(';')),'X-Baslik':encodeURIComponent(s.baslik)}});
  const d=await r.json();if(d.error)throw Error(d.error);
  saveSoon();toast('Kayıt projeye eklendi • '+d.path)
 }catch(e){toast('Kayıt klasöre yazılamadı, yalnızca tarayıcıda • '+e.message)}
}
// Gives each scene the newest recording kept for it in the project's folder.
async function restoreTakes(){
 if(!cap.takes||window.pack||!p.folder)return 0;
 const rows=await fetch('kayitlar/'+encodeURIComponent(p.folder)).then(r=>r.ok?r.json():[]).catch(()=>[]);
 let n=0;
 for(const [i,s] of p.scenes.entries()){
  const name=s.baslik.slice(0,78),same=rows.filter(r=>r.baslik===name);
  // The same scene, or a scene of that name if the film was rebuilt with another order.
  const row=same.filter(r=>r.scene===i).at(-1)||(p.scenes.filter(x=>x.baslik.slice(0,78)===name).length===1?same.at(-1):null);
  if(!row)continue;
  try{
   const r=await fetch('output/'+encodeURIComponent(p.folder)+'/takes/'+row.file);if(!r.ok)throw Error(row.file);
   const url=await asData(await r.blob()),buf=await decode(url);if(buf.duration>59.7)continue;
   Object.assign(s,{voice:url,inV:0,outV:0,delay:0,cues:[],enhance:true});await fitVoice(s);n++
  }catch(e){console.warn('Kayıt açılamadı',e)}
 }
 return n
}
attach('chooseAudio','voiceFile',f=>setVoice(cur(),f));
attach('chooseMusic','musicFile',async f=>{let src=await asData(f);await decode(src);p.custom=src;p.music='custom';setup()});
$('delSound').onclick=()=>{stop();cur().voice='';cur().cues=[];sync();waveform();saveSoon()};
async function post(path,body,wav=false){
 let r=await fetch('/'+path,{method:'POST',headers:{'X-Sahne':'1'},body});
 if(!r.ok)throw Error('Sunucudan yanıt alınamadı.');
 if(wav&&r.headers.get('content-type')==='audio/wav')return await r.blob();
 const obj=await r.json();if(obj.error)throw Error(obj.error);return obj
}
$('tts').onclick=async()=>{
 stop();const s=cur();$('tts').disabled=true;$('tts').textContent='Ses üretiliyor…';
 try{await setVoice(s,await post('ses',JSON.stringify({text:s.speech||[s.baslik,s.metin].join(' '),lang:s.lang}),true),false)}catch(e){fail(e)}
 $('tts').disabled=false;$('tts').textContent='Ses üret'
};
const musicPath=()=>p.music==='tema'?'tema.mp3':p.music==='custom'?p.custom:'';
let waveId=0;
async function waveform(){
 let req=++waveId;
 try{
  const c=$('wave'),w=Math.max(8,Math.floor($('track').clientWidth)),path=musicPath(),buf=path?await decode(path):null;
  const voices=await Promise.all(p.scenes.map(s=>s.voice?Voice.prepare(s).then(d=>d.buffer):null));
  if(req!==waveId)return;
  c.width=w;c.height=34;let ctx=c.getContext('2d');
  for(let x=0;x<w;x+=3){
   const time=total()*x/w,[i,dt]=locate(p,time),v=voices[i]||buf;if(!v)continue;
   let a=v.getChannelData(0),j=Math.floor((voices[i]?dt-p.scenes[i].delay:time%v.duration)*v.sampleRate),amp=0;
   for(let z=0;z<500;z+=7)amp=Math.max(amp,Math.abs(a[j+z]||0));
   let h=clip(amp*(voices[i]?51:p.volume*.92),1,15);ctx.fillStyle=voices[i]?'#aadcc5':'#7998b7';ctx.fillRect(x,17-h,1.8,h*2)
  }
 }catch(e){fail(e)}
}
async function mixed(withMusic=true){
 const len=total();if(len>600)throw Error('Projeyi en fazla 10 dakikalık bölümlere ayır.');
 const rate=48000,frames=Math.round(len*rate),context=new OfflineAudioContext(1,frames,rate);
 const scenes=p.scenes.slice(),music=withMusic&&musicPath(),volume=p.volume/100,duck=p.duck;
 let when=0;
 for(const s of scenes){
  if(s.voice&&s.delay<s.sure){
   const {buffer}=await Voice.prepare(s);
   const node=context.createBufferSource(),gain=context.createGain(),from=when+s.delay,dur=Math.min(buffer.duration,s.sure-s.delay);
   node.buffer=buffer;node.connect(gain);gain.connect(context.destination);
   gain.gain.setValueAtTime(0,from);
   gain.gain.linearRampToValueAtTime(s.volumeV/100,from+Math.min(.004,dur/4));
   gain.gain.setValueAtTime(s.volumeV/100,from+Math.max(dur/4,dur-.015));
   gain.gain.linearRampToValueAtTime(0,from+dur);node.start(from,0,dur)
  }when+=s.sure
 }
 const output=await context.startRendering(),speech=output.getChannelData(0);
 if(music&&volume>0){
  const bg=new OfflineAudioContext(1,frames,rate),src=bg.createBufferSource();
  src.buffer=await decode(music);src.loop=true;src.connect(bg.destination);src.start();
  const data=(await bg.startRendering()).getChannelData(0);
  if(duck)Voice.duck(speech,data,480,rate);
  for(let i=0;i<frames;i++)speech[i]+=volume*data[i]*Math.min(1,(frames-i)/24000)
 }
 for(let i=0;i<frames;i++)if(Math.abs(speech[i])>.88)speech[i]=Math.sign(speech[i])*(.88+.1*Math.tanh((Math.abs(speech[i])-.88)*10));
 return output
}
function wav(buf){
 const frames=buf.getChannelData(0),d=new DataView(new ArrayBuffer(44+2*frames.length));
 const s=(i,t)=>[...t].forEach((ch,j)=>d.setUint8(i+j,ch.charCodeAt(0))),u=(i,v)=>d.setUint32(i,v,true),h=(i,v)=>d.setUint16(i,v,true);
 s(0,'RIFF');u(4,36+frames.length*2);s(8,'WAVEfmt ');u(16,16);h(20,1);h(22,1);u(24,buf.sampleRate);u(28,buf.sampleRate*2);h(32,2);h(34,16);s(36,'data');u(40,frames.length*2);
 frames.forEach((v,i)=>d.setInt16(44+2*i,32766*clip(v,-1,1),true));return d.buffer
}
let playRequest=0;
function stop(){
 Stock.pause();silenceTake();playRequest++;playing=false;cancelAnimationFrame(anim);if(mix){try{mix.stop()}catch{}mix=null}icon($('play'),'play')
}
$('play').onclick=async()=>{
 if(playing){stop();return}
 try{
  let id=++playRequest;playing=true;icon($('play'),'pause');if(t>=total()-.001)t=0;
  let player=audio();await player.resume();const sound=await mixed();if(id!==playRequest)return;
  mix=player.createBufferSource();mix.buffer=sound;if(!muted)mix.connect(player.destination);
  const initial=t,ref=player.currentTime;mix.start(0,t);
  function step(){t=Math.min(total(),initial+player.currentTime-ref);frame();if(t>=total()){stop();return}anim=requestAnimationFrame(step)}step()
 }catch(e){stop();fail(e)}
};
$('mute').onclick=()=>{muted=!muted;icon($('mute'),muted?'mute':'vol');if(mix){mix.disconnect();if(!muted)mix.connect(ac.destination)}};
document.addEventListener('keydown',e=>{if($('film').hidden&&e.code==='Space'&&!['INPUT','TEXTAREA','SELECT','BUTTON'].includes(e.target.tagName)&&!document.querySelector('dialog[open]')){e.preventDefault();$('play').click()}});
let cancelled=false;
async function recordBrowser(c){
 if(!window.MediaRecorder||!MediaRecorder.isTypeSupported('video/webm;codecs=vp8,opus'))throw Error('WebM için güncel Chrome veya Edge kullan.');
 const ac=audio();await ac.resume();
 const sound=await mixed(),src=ac.createBufferSource(),dest=ac.createMediaStreamDestination();
 src.buffer=sound;src.connect(dest);const stream=c.captureStream(30);
 stream.addTrack(dest.stream.getAudioTracks()[0]);let chunks=[],rec,raf;
 try{
  rec=new MediaRecorder(stream,{mimeType:'video/webm;codecs=vp8,opus',videoBitsPerSecond:8500000});
  rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
  await Stock.seek(p,0);paint(c,p,0);
  await new Promise((ok,no)=>{
   rec.onstop=ok;rec.onerror=()=>no(Error('Tarayıcı kaydı durdu.'));
   rec.start();src.start();let begin=ac.currentTime;
   function step(){
    if(rec.state==='inactive')return;
    if(cancelled){rec.stop();return}
    const sec=ac.currentTime-begin,pct=Math.floor(100*clip(sec/total()));
    Stock.follow(p,Math.min(sec,total()),true);paint(c,p,Math.min(sec,total()));$('meter').value=pct;$('report').textContent='Kayıt • %'+pct;
    if(sec>=total())rec.stop();else raf=requestAnimationFrame(step)
   }step()
  });
  if(cancelled)throw Error('Kayıt iptal edildi.');
  const url=URL.createObjectURL(new Blob(chunks,{type:'video/webm'}));
  if($('download').href.startsWith('blob:'))URL.revokeObjectURL($('download').href);
  $('download').href=url;$('download').download=p.title+'.webm';$('download').textContent='WebM indir';$('download').hidden=false;
  $('report').textContent='Kayıt hazır. Dosyayı indir.'
 }finally{cancelAnimationFrame(raf);try{src.stop()}catch{}stream.getTracks().forEach(x=>x.stop())}
}
$('export').onclick=()=>{
 stop();$('meter').hidden=$('download').hidden=$('toYoutube').hidden=true;$('report').textContent='';
 $('renderInfo').textContent=p.title+'  •  '+fmt(total())+' saniye  •  '+(p.ratio==='land'?'16∶9':'9∶16');
 $('credits').hidden=!Producer.credits(p);$('render').showModal()
};
$('render').oncancel=e=>{if(busy)e.preventDefault()};
$('toYoutube').onclick=()=>{$('render').close();$('publish').click()};
$('cancel').onclick=()=>cancelled=true;
// Every scene is a shot of a finished film, shown as it is: nothing is drawn over it.
function filmOnly(){
 return p.ratio==='land'&&!p.progress&&!p.fade&&p.scenes.every(s=>s.tip==='film'&&/^data:video\/mp4;base64,/.test(s.pic))
}
function dataBytes(url){
 const text=atob(url.slice(url.indexOf(',')+1)),bytes=new Uint8Array(text.length);
 for(let i=0;i<text.length;i++)bytes[i]=text.charCodeAt(i);
 return bytes
}
function done(file){
 $('meter').value=100;$('report').textContent='Tamamlandı • '+file;$('download').href='/'+file;$('download').download=file;$('download').hidden=false;
 const sig=projectSig();if(sig){p.video={src:file,filename:file,label:'Dışa aktarılan MP4',cover:'',sig};saveSoon()}$('toYoutube').hidden=false
}
$('start').onclick=async()=>{
 if(busy)return;
 let job;busy=true;cancelled=false;
 $('start').hidden=$('closeRender').hidden=$('download').hidden=$('toYoutube').hidden=true;$('meter').hidden=$('cancel').hidden=false;
 $('meter').value=0;$('report').textContent='Sesler birleştiriliyor…';
 try{
  if(p.scenes.some(s=>s.tip==='model'&&(!s.obj||s.section))&&!Model3D.available())throw Error('3D için WebGL 2 etkin olmalı.');
  if(p.scenes.some(s=>s.tip==='image'&&!s.pic))throw Error('Fotoğraf şablonuna görsel ekle.');
  let size=+$('resolution').value,w=size*16/9,c=p.ratio==='land'?sheet(w,size):sheet(size,w),fps=+$('fps').value,n=Math.round(total()*fps);
  if(window.pack){await recordBrowser(c);return}
  const sound=wav(await mixed());
  if(filmOnly()){
   // The shots are already rendered. The server joins them with the new sound instead of repainting each frame.
   job=(await post('film/'+n+'/'+fps+'/'+size,sound)).id;
   let at=0;
   for(const [i,s] of p.scenes.entries()){
    if(cancelled)throw Error('Çıktı iptal edildi.');
    const count=Math.round((at+s.sure)*fps)-Math.round(at*fps);at+=s.sure;
    await post('klip/'+job+'/'+i+'/'+count,new Blob([dataBytes(s.pic)],{type:'video/mp4'}));
    const pc=Math.floor(40*(i+1)/p.scenes.length);$('meter').value=pc;$('report').textContent='Film sahneleri hazırlanıyor • '+(i+1)+' / '+p.scenes.length
   }
   $('cancel').hidden=true;$('meter').value=45;$('report').textContent='MP4 birleştiriliyor… Film sahneleri yeniden çizilmiyor.';
   let {file}=await post('birlestir/'+job);job=null;
   done(file);return
  }
  job=(await post('basla/'+n+'/'+fps,sound)).id;
  for(let j=0;j<n;){
   const start=j,parts=[];
   for(let k=0;k<8&&j<n;k++,j++){
    if(cancelled)throw Error('Çıktı iptal edildi.');
    await Stock.seek(p,j/fps);paint(c,p,j/fps);
    let blob=await new Promise(ok=>c.toBlob(ok,'image/jpeg',.965));
    let bin=new DataView(new ArrayBuffer(4));bin.setUint32(0,blob.size);parts.push(bin,blob)
   }
   await post('kare/'+job+'/'+start,new Blob(parts));
   const pc=Math.floor(99*j/n);$('meter').value=pc;$('report').textContent='Görüntü işleniyor • %'+pc+'   ('+j+' / '+n+')'
  }
  $('cancel').hidden=true;$('report').textContent='MP4 hazırlanıyor…';
  let {file}=await post('bitir/'+job);job=null;
  done(file)
 }catch(e){$('report').textContent=e.message;if(job)await post('iptal/'+job).catch(()=>{})}
 finally{Stock.pause();busy=false;frame();$('closeRender').hidden=$('start').hidden=false;$('cancel').hidden=true}
};
async function boot(){
 document.body.inert=true;
 try{
  const [last,_,status]=await Promise.all([loadDb().catch(()=>null),loadEarth(),window.pack?{tts:false,mp4:true}:fetch('status').then(r=>r.json()),document.fonts.load('800 32px Manrope'),document.fonts.load('540 27px Manrope')]);
  cap=status;$('tts').disabled=!cap.tts;$('ttsHelp').textContent=(cap.tts?'Piper DFKI • Deneme sesi. ':'Türkçe deneme sesi için ses_kur.py çalıştır. ')+'Eğitim verisi CC BY-NC-SA. Gelir getiren yayınlarda kendi sesini tercih et.';
  if(window.pack){
   $('fpsBlock').hidden=$('fourK').hidden=$('tts').hidden=true;
   $('start').textContent='WebM oluştur';$('ttsHelp').textContent='Türkçe yapay ses ve kare kare MP4 üretimi için masaüstü paketini kullan.';
   $('formatNote').textContent='Tarayıcı kaydı • WebM • 30 fps hedefi. Kayıt bitene kadar sekmeyi ön planda tut.';$('menu').querySelector('p').textContent='Yerel dosya kaydı tarayıcıya göre değişir. Kapatmadan önce projeyi indir.';
  }
  if(!cap.mp4){$('export').disabled=true;toast('FFmpeg yok. kur.py çalıştır.')}
  wireWorkshop();wireExtras();await wireProducer(wireStock());await load(last||window.privatePreset?.project||(Model3D.available()?howTo():demo()));if(!Model3D.available())toast('Cıvata ve kesit için WebGL 2 gerekli. OBJ önizlemesi kullanılabilir.');
 }catch(e){console.error(e);toast('Açılış sorunu • '+e.message);setup()}
 finally{document.body.inert=false}
}
window.addEventListener('DOMContentLoaded',()=>{bindPublication();bindFilm(boot)});
