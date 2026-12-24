'use strict';
// A film is the rendered file. It has its own clock and never runs the canvas or scene mixer.
function bindFilm(bootEditor){
 const panel=$('film'),video=$('filmPlayer'),rail=$('filmShots'),track=$('filmTrack');
 const preset=window.privatePreset;
 let editor=false,original=null,data=null,localUrl='',remoteUrl='',selected=-1,revision=0,resume=null;
 // Finished lessons from the local server's output folder, newest first.
 let local=[],sample=false;
 const help=$('filmHelp').textContent;
 const pad=n=>String(n).padStart(2,'0');
 $('filmLogo').append(document.querySelector('header .logo').cloneNode(true));
 function message(text){
  $('filmAlert').hidden=!text;
  $('filmAlert').textContent=text
 }
 function asset(id,url,name){
  const a=$(id);
  a.hidden=!url;
  if(url){a.href=url;a.download=name||''}else a.removeAttribute('href')
 }
 function switchMode(film){
  panel.hidden=!film;
  document.body.classList.toggle('screening',film);
  document.title=film?'Sahne • '+data.title:'Sahne • Video stüdyosu'
 }
 function update(){
  if(!data)return;
  const now=video.currentTime||0;
  let index=data.scenes.length-1;
  while(index>0&&data.scenes[index][0]>now+.002)index--;
  $('filmClock').textContent=clocks(now)+' / '+clocks(data.duration);
  if(index===selected)return;
  selected=index;
  $('filmPrev').disabled=index<=0;
  $('filmNext').disabled=index>=data.scenes.length-1;
  $('filmNow').textContent=pad(index+1)+'   '+data.scenes[index][1];
  for(const list of [rail,track]){
   [...list.children].forEach((el,k)=>el.classList.toggle('current',k===index))
  }
  const el=rail.children[index];
  if(el){
   const b=el.getBoundingClientRect(),r=rail.getBoundingClientRect();
   if(b.top<r.top||b.bottom>r.bottom)rail.scrollTop+=b.top-r.top-r.height*.36
  }
 }
 function show(edition){
  data=edition;
  window.filmEdition=edition;
  selected=-1;
  $('filmTitle').textContent=data.title;
  $('filmLabel').textContent=data.label;
  $('filmCount').textContent=data.scenes.length;
  rail.replaceChildren();track.replaceChildren();
  $('editDraft').textContent=data.project?'Projede düzenle':'Taslağa geç';
  $('filmHelp').textContent=data.project?'Projede düzenle bu filmin sahnelerini editöre açar. Sahneleri kısaltabilir, sıralayabilir, sesini değiştirip yeni MP4 alabilirsin. Ekrandaki yazılar ve 3D hareketler için bölümü YAML’dan yeniden çiz.':help;
  const sheet=data===original?data.sheet||preset?.sheet:null;
  data.scenes.forEach(([at,title],i)=>{
   const row=document.createElement('button'),marker=document.createElement('button');
   const number=document.createElement('small'),caption=document.createElement('span'),time=document.createElement('time');
   number.textContent=pad(i+1);caption.textContent=title;time.textContent=clocks(at);
   if(sheet){
    const image=document.createElement('i'),rows=Math.ceil(data.scenes.length/3);
    image.style.backgroundImage='url("'+sheet+'")';
    image.style.backgroundSize='300% '+rows*100+'%';
    image.style.backgroundPosition=(i%3)*50+'% '+(Math.floor(i/3)*100/Math.max(1,rows-1))+'%';
    row.append(image)
   }else row.append(number);
   row.append(caption,time);
   marker.style.flex=String((data.scenes[i+1]?.[0]??data.duration)-at);
   marker.textContent=pad(i+1);marker.title=clocks(at)+'  '+title;
   marker.setAttribute('aria-label',marker.title);
   row.onclick=marker.onclick=()=>seek(i);
   rail.append(row);track.append(marker)
  });
  update()
 }
 async function seek(i){
  if(!video.readyState)return message('Video hazır olduğunda sahneye geçebilirsin.');
  const at=data.scenes[i]?.[0];
  if(at===undefined)return;
  const id=++revision;
  if(at>0&&/^https?:/.test(video.src)&&(!video.seekable.length||video.seekable.end(video.seekable.length-1)<at)){
   message('İleri sarma için video belleğe alınıyor…');
   try{
    const response=await fetch(video.src,{mode:'same-origin'});
    if(!response.ok)throw Error();
    const blob=await response.blob();
    if(id!==revision)return;
    remoteUrl=URL.createObjectURL(blob);
    resume={at,play:!video.paused};
    video.src=remoteUrl;
    return
   }catch{if(id===revision)message('Videoyu indirip Yerel video seç ile aç.');return}
  }
  message('');video.currentTime=at;update()
 }
 function source(file){
  ++revision;resume=null;
  video.pause();
  for(const url of [localUrl,remoteUrl])if(url)URL.revokeObjectURL(url);
  remoteUrl='';
  localUrl=file?URL.createObjectURL(file):'';
  $('filmRestore').hidden=!file;
  $('filmFormat').textContent='';
  message('');
  if(file){
   show({title:file.name,label:'Yerel video',duration:0,scenes:[[0,'Video']],video:localUrl});
   video.removeAttribute('poster')
  }else{
   show(original);
   if(original.cover)video.poster=original.cover;else video.removeAttribute('poster')
  }
  asset('filmSave',data.video,file?.name||data.filename||data.video);
  asset('filmSound',!file&&(data.sound||preset?.sound),'Anlatim.wav');
  asset('filmSrt',data.srt,'Altyazi.srt');
  video.src=data.video;
  video.load()
 }
 video.onloadedmetadata=()=>{
  if(resume){
   const {at,play}=resume;resume=null;video.currentTime=at;
   if(play)video.play().catch(()=>{});
   message('');update();return
  }
  $('filmFormat').textContent=video.videoHeight+'p  ·  '+(video.videoWidth>video.videoHeight?'Yatay':'Dikey');
  if(localUrl&&Number.isFinite(video.duration)){
   // A selected video has no verified association with the project or its captions.
   show({...data,duration:video.duration})
  }
 };
 video.ontimeupdate=video.onseeked=update;
 video.onerror=()=>message(sample&&!localUrl
  ?'Bu bilgisayarda henüz bitmiş film yok. Bölümü Seslendir.command ile kendi sesinle üret veya “python -m tools.lesson examples/esp32/bolum.yaml --out output/dron-01” komutunu çalıştır. Film hazır olunca burada açılır.'
  :'Video açılamadı. Paket klasörünü tamamen çıkar veya Yerel video seç ile MP4 dosyanı aç.');
 $('filmPrev').onclick=()=>seek(selected-1);
 $('filmNext').onclick=()=>seek(selected+1);
 $('filmLocal').onclick=()=>$('filmFile').click();
 $('filmFile').onchange=e=>{const f=e.target.files[0];if(f)source(f);e.target.value=''};
 $('filmRestore').onclick=()=>source(null);
 $('filmPublish').onclick=()=>{video.pause();$('officialTab').click()};
 $('editDraft').onclick=async()=>{
  video.pause();
  const project=!localUrl&&data?.project;
  if(project&&!confirm('Açık proje bu filmin sahneleriyle değişecek. Bu filme kaydettiğin sesler geri gelir; her kayıt output/ altındaki proje klasöründe, takes/ içinde durur. Diğer düzenlemeler için gerekirse önce Proje → Projeyi indir. Devam edilsin mi?'))return;
  switchMode(false);
  if(!editor){editor=true;await bootEditor()}
  if(!project)return;
  try{
   const response=await fetch(project);
   if(!response.ok)throw Error('Film projesi okunamadı.');
   await load(await response.json());
   // The film's folder keeps the recordings made for its scenes; the newest of each comes back.
   if(data.id)p.folder=data.id;
   const mine=await restoreTakes();saveNow();
   toast(mine?'Film sahneleri açıldı • '+mine+' sahnede kendi kaydın geri geldi':'Film sahneleri açıldı • '+p.title)
  }catch(e){fail(e)}
 };
 $('filmPick').onchange=e=>{original=local[+e.target.value];source(null)};
 document.addEventListener('keydown',e=>{
  if(panel.hidden||e.target===video||document.querySelector('dialog[open]')||e.target.closest('button,a,input'))return;
  if(e.code==='Space'){e.preventDefault();if(video.paused)video.play().catch(()=>{});else video.pause()}
  if(e.code==='ArrowRight')seek(selected+1);
  if(e.code==='ArrowLeft')seek(selected-1)
 });
 async function open(){
  if(editor)stop();
  if($('templates').open)$('templates').close();
  try{
   if(!window.pack&&!preset){
    // Pick up lessons rendered while the page was open.
    const list=await fetch('filmler').then(r=>r.ok?r.json():[]).catch(()=>[]);
    const key=rows=>rows.map(f=>f.id+'@'+f.time).join('|');
    if(key(list)!==key(local)){local=list;original=null}
   }
   if(!original){
    $('filmPick').replaceChildren(...local.map((f,i)=>new Option(f.title+' · '+f.id,i)));
    $('filmPick').hidden=local.length<2;
    sample=!preset&&!local.length;
    original=preset?.publication||local[0]||await resource('esp32-yayin.json');
    for(const field of ['video','cover','srt']){
     const embedded=$(field+'Bytes');
     if(!embedded)continue;
     const parts=[],base=embedded.textContent;
     for(let i=0;i<base.length;i+=262144){
      const str=atob(base.slice(i,i+262144)),bytes=new Uint8Array(str.length);
      for(let j=0;j<str.length;j++)bytes[j]=str.charCodeAt(j);
      parts.push(bytes)
     }
     embedded.remove();
     original={...original,filename:original.filename||original.video,[field]:URL.createObjectURL(new Blob(parts,{type:embedded.type}))}
    }
    source(null)
   }
   switchMode(true)
  }catch(e){
   if(!editor){editor=true;await bootEditor()}
   fail(e)
  }
 }
 $('filmOpen').onclick=$('original').onclick=open;
 if(preset?.publication||location.hash==='#film')open();
 else{editor=true;bootEditor()}
}
