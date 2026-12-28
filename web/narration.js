'use strict'
;(()=>{
const $=id=>document.getElementById(id), canvas=$('screen'), rate=48000
const pad=n=>String(n).padStart(2,'0'), clock=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t%60))
const notice=s=>$('notice').textContent=s, status=s=>$('status').textContent=s
const wait=ms=>new Promise(r=>setTimeout(r,ms))
let doc,yaml,seq,takes={},cut=0,index=0,pos=0,db,ctx,player,session,pending=false,cancel=false
const current=()=>seq.list[index]
const recorded=()=>seq.list.filter(q=>q.take).length
const key=()=>doc.id+'/'
const fileName=()=>doc.id+(cut?'-short-'+cut:'-ana')
function download(name,data,type){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([data],{type}));a.download=name;a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),60000)
}
let preset
const publication=YouTubePrep.bind({
  getSeq:()=>seq,getPreset:()=>preset,
  onSwitch:()=>{if(pending)return false; stop();return true},
  seek:select,
  saveFile:(name,data,type)=>download(fileName()+'-'+name,data,type),
  saveImage:()=>{
    const image=document.createElement('canvas'),name=fileName()+'-kapak.jpg'
    image.width=canvas.width;image.height=canvas.height
    Tech.draw(image,seq,pos,false,true)
    image.toBlob(blob=>{if(blob)download(name,blob,'image/jpeg')},'image/jpeg',.93)
  }
})
function openDB(){
  return new Promise((ok,fail)=>{
    const req=indexedDB.open('sahne-cumleler',1)
    req.onupgradeneeded=()=>req.result.createObjectStore('takes')
    req.onerror=()=>fail(req.error)
    req.onsuccess=()=>ok(req.result)
  })
}
async function loadTakes(id){
  if(!db)return {}
  return new Promise((ok,fail)=>{
    const store=db.transaction('takes').objectStore('takes')
    const req=store.getAll(IDBKeyRange.bound(id+'/',id+'/\uffff'))
    req.onsuccess=()=>ok(Object.fromEntries(req.result.map(t=>[t.id,t])))
    req.onerror=()=>fail(req.error)
  })
}
async function persist(changes){
  if(!db)throw Error('Yerel depolama kapalı.')
  await new Promise((ok,fail)=>{
    const tx=db.transaction('takes','readwrite'), store=tx.objectStore('takes')
    for(const [id,take] of Object.entries(changes)){
      if(take)store.put(take,key()+id)
      else store.delete(key()+id)
    }
    tx.oncomplete=ok;tx.onabort=()=>fail(tx.error)
  })
}
function parse(text){
  const d=jsyaml.load(text,{schema:jsyaml.JSON_SCHEMA})
  if(!/^[a-z0-9_-]{1,60}$/i.test(d?.id||'')||!Array.isArray(d.scenes)||d.scenes.length>100||
     !Array.isArray(d.shorts)||d.shorts.length>50||typeof d.title!=='string')throw Error('Geçersiz bölüm.')
  for(const s of d.scenes){
    if(typeof s.label!=='string'||!Object.hasOwn(s,'lines')||!Object.hasOwn(s,'art')||
       ['constructor','__proto__','toString'].includes(s.art)||Object.keys(s.lines).length>100)throw Error('Geçersiz sahne.')
  }
  for(let k=0;k<=d.shorts.length;k++) Tech.plan(d,k)
  return d
}
function activate(d,text,library,restore=false){
  doc=d;yaml=text;takes=library;cut=0
  selectMusic(restore)
  $('title').textContent=d.title
  $('episode').textContent=d.series+'     /     BÖLÜM '+d.episode
  $('cut').replaceChildren(new Option('Ana video  ·  16:9','0'))
  d.shorts.forEach((s,i)=>$('cut').add(new Option('Short '+(i+1)+'  ·  '+s.title,String(i+1))))
  rebuild(0)
}
function rebuild(at){
  stop()
  seq=Tech.plan(doc,cut,takes)
  canvas.width=cut?1080:1920;canvas.height=cut?1920:1080
  $('frame').classList.toggle('short',!!cut)
  $('seek').max=seq.duration
  $('count').textContent=recorded()+' / '+seq.list.length+' kayıt'
  $('progress').max=seq.list.length;$('progress').value=recorded()
  $('total').textContent=seq.list.length+' satır  ·  '+clock(Math.round(seq.duration))
  $('lines').replaceChildren()
  seq.list.forEach((q,k)=>{
    const btn=document.createElement('button')
    for(const [name,value] of [['small',pad(k+1)],['span',q.text],['small',(q.take?'✓ ':'')+q.len.toFixed(1)+'s']]){
      const el=document.createElement(name);el.textContent=value
      if(q.take&&name==='small')el.className='ready'
      btn.append(el)
    }
    btn.onclick=()=>select(k)
    $('lines').append(btn)
  })
  select(at)
  publication.refresh()
  const missing=seq.list.length-recorded()
  status(missing?missing+' cümle için kayıt bekleniyor. Kayıt ekledikçe video süresi sesine uyar.':'Tüm kayıtlar hazır. Seçili kurguyu kendi sesinle indirebilirsin.')
}
function controls(){
  const q=current()
  $('prev').disabled=!index
  $('next').disabled=index===seq.list.length-1
  $('missing').disabled=recorded()===seq.list.length
  $('listen').disabled=$('deleteTake').disabled=!q.take
  $('wav').disabled=!recorded()
  $('rec').textContent=q.take?'● Yeniden kaydet':'● Kaydet'
  $('save').disabled=!Object.keys(takes).length
}
function lock(on){
  pending=on
  for(const e of document.querySelectorAll('button,input,select'))e.disabled=on
  if(!on&&seq)controls()
}
function focusCue(k){
  index=k
  const q=current()
  $('where').textContent='SAHNE '+pad(q.i+1)+'   /   CÜMLE '+pad(index+1)
  $('prompt').textContent=q.text
  const links=doc.shorts.flatMap((s,i)=>s.cues.includes(q.id)?[i+1]:[])
  $('shared').textContent=(links.length?'Ana video + Shorts '+links.join(', '):'Yalnız ana video')+
    (q.take?'  ·  '+q.take.duration.toFixed(1)+' sn kayıt':'  ·  Kayıt bekliyor')
  const rows=$('lines'),btn=rows.children[index]
  rows.querySelector('.current')?.classList.remove('current')
  btn.classList.add('current')
  const offset=btn.getBoundingClientRect().top-rows.getBoundingClientRect().top
  if(offset<0||offset+btn.offsetHeight>rows.clientHeight)rows.scrollTop+=offset-rows.clientHeight/3
  if(!pending)controls()
}
function draw(t){
  pos=Math.max(0,Math.min(seq.duration,t))
  $('clock').textContent=clock(pos)+' / '+clock(Math.round(seq.duration))
  $('seek').value=pos
  const q=seq.at(pos)
  if(q!==current())focusCue(seq.list.indexOf(q))
  Tech.draw(canvas,seq,pos,$('captions').checked)
}
function select(k){
  stop();notice('');focusCue(k);draw(current().start)
}
$('prev').onclick=()=>select(index-1)
$('next').onclick=()=>select(index+1)
$('missing').onclick=()=>select(seq.list.findIndex(q=>!q.take))
$('seek').oninput=e=>{stop();draw(+e.target.value)}
$('captions').onchange=()=>draw(pos)
$('cut').onchange=e=>{cut=+e.target.value;rebuild(0)}
async function audio(){
  ctx??=new AudioContext({sampleRate:rate})
  await ctx.resume()
  return ctx
}
let song,config
function showMusic(){
  $('music').checked=config.enabled
  $('volume').value=config.volume
  $('volumeText').textContent='%'+config.volume
  $('musicHint').textContent=config.enabled&&config.volume>0 ?
    'İzlerken ve MP4’te çalar. Anlatım sırasında '+config.duck+' dB kısılır.' : 'Müzik kapalı. Anlatım kayıtların korunur.'
}
function selectMusic(restore){
  const cfg=Score.settings(doc.music)
  if(restore)try{
    const saved=JSON.parse(localStorage.getItem('sahne-music/'+doc.id))
    if(saved)Object.assign(cfg,{volume:Score.settings(saved).volume,enabled:saved.enabled===true})
  }catch{}
  config=cfg
  showMusic()
}
function musicConfig(){
  return {...Score.settings(doc.music,cut),volume:config.volume,enabled:config.enabled}
}
function templateText(){
  const initial=Score.settings(doc.music)
  if(initial.enabled===config.enabled&&initial.volume===config.volume)return yaml
  const music={...doc.music,enabled:config.enabled,volume:config.volume}
  return jsyaml.dump({...doc,music},{lineWidth:-1,noRefs:true})
}
function adjustMusic(e){
  config.enabled=$('music').checked
  config.volume=Number($('volume').value)
  if(e.target===$('volume')&&config.volume>0)config.enabled=true
  showMusic()
  try{localStorage.setItem('sahne-music/'+doc.id,JSON.stringify({volume:config.volume,enabled:config.enabled}))}catch{}
  if(player?.volume)player.volume.gain.setTargetAtTime(config.enabled?config.volume/100:0,ctx.currentTime,.022)
  else if(player&&!player.single&&config.enabled){stop();play(false)}
}
$('music').onchange=adjustMusic
$('volume').oninput=adjustMusic
async function getMusic(){
  if(!song){
    const data=$('soundtrack').textContent.trim()
    const bytes=data ? (Uint8Array.fromBase64?Uint8Array.fromBase64(data):Uint8Array.from(atob(data),c=>c.charCodeAt(0))).buffer :
      await (await fetch('ai-002.mp3')).arrayBuffer()
    song=await ctx.decodeAudioData(bytes)
  }
  return song
}
function startMusic(track,start,when){
  const m=musicConfig(),source=ctx.createBufferSource(),automation=ctx.createGain(),level=ctx.createGain()
  source.buffer=track;source.loop=true
  level.gain.value=m.enabled?m.volume/100:0
  automation.gain.setValueCurveAtTime(Score.envelope(seq,m,start),when,seq.duration-start)
  source.connect(automation).connect(level).connect(ctx.destination)
  player.music=source;player.volume=level
  source.start(when,(m.offset+start)%track.duration,seq.duration-start)
}
function mix(list=seq.list){
  const start=list[0].start, out=new Float32Array(Math.ceil((list.at(-1).end-start)*rate))
  for(const q of list)if(q.take){
    const offset=Math.round((q.start-start+doc.lead)*rate)
    out.set(q.take.pcm.subarray(0,out.length-offset),offset)
  }
  return out
}
function stop(){
  if(!player)return
  player.source?.stop();player.music?.stop();cancelAnimationFrame(player.frame);player=null
  $('play').textContent='▶ İzle';$('listen').textContent='Dinle'
}
async function play(single){
  const paused=player?.single===single
  stop()
  if(paused)return
  const currentPlay=player={single}
  const cue=current(),start=single?cue.start:pos>=seq.duration-.02?0:pos,end=single?cue.end:seq.duration
  try{
    const useMusic=!single&&config.enabled
    let now=()=>performance.now()/1000,zero=now()
    if(recorded()||useMusic){
      if(useMusic&&!song)$('play').textContent='Hazırlanıyor…'
      await audio()
      const track=useMusic?await getMusic():null
      if(player!==currentPlay)return
      if(recorded()){
        const samples=mix(single?[cue]:seq.list)
        const buffer=ctx.createBuffer(1,samples.length,rate)
        buffer.copyToChannel(samples,0)
        player.source=ctx.createBufferSource()
        player.source.buffer=buffer;player.source.connect(ctx.destination)
      }
      now=()=>ctx.currentTime
      zero=now()+.025
      if(track)startMusic(track,start,zero)
      player.source?.start(zero,single?0:start)
    }
    $(single?'listen':'play').textContent='Ⅱ Duraklat'
    function tick(){
      if(player!==currentPlay)return
      const t=start+Math.max(0,now()-zero)
      if(t>=end){stop();draw(single?cue.start:seq.duration);return}
      draw(t);player.frame=requestAnimationFrame(tick)
    }
    tick()
  }catch(e){if(player!==currentPlay)return;stop();notice('Oynatılamadı. '+e.message)}
}
$('listen').onclick=()=>play(true)
$('play').onclick=()=>play(false)

// Use Studio's shared speech analysis once per recording, never on a restored
// take or again in the Shorts mix. Warn about source problems before leveling.
async function clean(bytes){
  const input=await (await audio()).decodeAudioData(bytes)
  if(input.duration>120)throw Error('Tek cümle için en fazla 120 saniye seç.')
  const mono=new Float32Array(input.length)
  for(let ch=0;ch<input.numberOfChannels;ch++){
    const data=input.getChannelData(ch)
    for(let i=0;i<mono.length;i++)mono[i]+=data[i]/input.numberOfChannels
  }
  let clipped=0
  for(const sample of mono)if(Math.abs(sample)>=.99)clipped++
  const report=Voice.analyse(mono,rate,true)
  if(report.empty)throw Error('Ses algılanamadı. Mikrofon seviyesini kontrol et.')
  if(report.audio.length<rate*.25)throw Error('Kayıt çok kısa. Yeniden dene.')
  let message='Dinle veya sonraki cümleye geç.'
  if(clipped>=5)message='Ses çok yüksek olabilir. Dinle, bozulma varsa mikrofondan biraz uzaklaş.'
  else if(report.gain>17.9)message='Ses düşük olabilir. Dinle, gerekirse mikrofona biraz yaklaş.'
  return {pcm:report.audio,message}
}
async function change(result){
  const pcm=result?.pcm
  const {id,text}=current()
  const take=pcm?{id,text,pcm,duration:pcm.length/rate}:null
  if(take)takes[id]=take
  else delete takes[id]
  rebuild(index)
  try{
    await persist({[id]:take})
    notice(take?'Kaydedildi. '+result.message:'Kayıt silindi.')
  }catch{notice('Tarayıcıya kaydedilemedi. Kapatmadan önce kayıtları yedekle.')}
}
function release(){
  $('rec').classList.remove('hot')
  $('discard').hidden=true;$('level').value=0
  session=null;lock(false)
}
async function capture(){
  if(session){
    if(session.recorder.state==='recording')session.recorder.stop()
    return
  }
  stop();lock(true);notice('Mikrofon izni bekleniyor…')
  let stream
  try{
    await audio()
    stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:false,autoGainControl:false,noiseSuppression:true}})
    const recorder=new MediaRecorder(stream,{audioBitsPerSecond:192000})
    const meter=ctx.createAnalyser(),source=ctx.createMediaStreamSource(stream),chunks=[]
    source.connect(meter)
    const samples=new Float32Array(meter.fftSize)
    const job=session={recorder,discard:false}
    recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)}
    recorder.onerror=()=>{job.error=true}
    recorder.onstop=async()=>{
      clearInterval(job.interval);source.disconnect();stream.getTracks().forEach(s=>s.stop())
      $('rec').disabled=$('discard').disabled=true
      try{
        if(job.discard){notice('Vazgeçildi. Önceki kayıt korundu.');return}
        if(job.error)throw Error('Mikrofon kaydı kesildi.')
        notice('Kayıt düzenleniyor…')
        const bytes=await new Blob(chunks,{type:recorder.mimeType}).arrayBuffer()
        await change(await clean(bytes))
      }catch(e){notice('Kaydedilemedi. '+e.message)}
      finally{release()}
    }
    recorder.start()
    const begin=performance.now()
    $('rec').classList.add('hot');$('rec').textContent='■ Durdur ve kaydet'
    $('rec').disabled=$('discard').disabled=$('discard').hidden=false
    notice('Kayıt başladı.')
    job.interval=setInterval(()=>{
      meter.getFloatTimeDomainData(samples)
      const level=samples.reduce((m,v)=>Math.max(m,Math.abs(v)),0)
      $('level').value=level
      const sec=(performance.now()-begin)/1000
      notice('● '+sec.toFixed(1)+' sn'+(level>.96?'  ·  Ses çok yüksek, biraz uzaklaş.':'  ·  Kaydediliyor'))
      if(sec>118&&recorder.state==='recording')recorder.stop()
    },100)
  }catch(e){
    stream?.getTracks().forEach(track=>track.stop());release()
    notice('Mikrofon açılamadı. Site iznini kontrol et veya ses dosyası seç. '+e.name)
  }
}
$('rec').onclick=capture
$('discard').onclick=()=>{if(session){session.discard=true;capture()}}
$('deleteTake').onclick=async()=>{
  if(!confirm('Bu cümlenin kaydı ana videodan ve bağlı Shorts kurgularından silinsin mi?'))return
  lock(true);try{await change(null)}finally{lock(false)}
}
function choose(button,field,action){
  $(button).onclick=()=>{stop();$(field).click()}
  $(field).onchange=async e=>{
    const f=e.target.files[0];e.target.value=''
    if(!f)return
    lock(true)
    try{
      if(f.size>150000000)throw Error('Dosya çok büyük.')
      await action(f)
    }catch(err){notice('Açılamadı. '+err.message)}
    finally{lock(false)}
  }
}
choose('upload','audioFile',async f=>change(await clean(await f.arrayBuffer())))
choose('openYaml','yamlFile',async f=>{
  const text=await f.text(),d=parse(text)
  activate(d,text,await loadTakes(d.id))
  notice('Şablon açıldı. Aynı kimlik ve metne sahip kayıtlar eşlendi.')
})
$('yaml').onclick=()=>download(doc.id+'.yaml',templateText(),'text/yaml')
function encode(samples){
  const u8=new Uint8Array(samples.buffer,samples.byteOffset,samples.byteLength)
  let result=''
  for(let i=0;i<u8.length;i+=24576)result+=btoa(String.fromCharCode(...u8.subarray(i,i+24576)))
  return result
}
$('save').onclick=()=>{
  const rows=Tech.plan(doc,0,takes).list.filter(q=>q.take).map(q=>({id:q.id,data:encode(q.take.pcm)}))
  download(doc.id+'-kayitlar.sahne',JSON.stringify({format:'sahne-cumle-1',yaml:templateText(),rows}),'application/json')
}
choose('load','backupFile',async f=>{
  const data=JSON.parse(await f.text())
  if(data.format!=='sahne-cumle-1')throw Error('Bir cümle kaydı yedeği seç.')
  const d=parse(data.yaml),items=Tech.plan(d).list,library=await loadTakes(d.id),patch={}
  for(const row of data.rows){
    const q=items.find(v=>v.id===row.id)
    if(!q||row.data.length>rate*120*6)throw Error('Geçersiz cümle.')
    const bytes=atob(row.data)
    const a=new Uint8Array(bytes.length)
    for(let i=0;i<a.length;i++)a[i]=bytes.charCodeAt(i)
    const pcm=new Float32Array(a.buffer)
    if(!pcm.length||!pcm.every(n=>Math.abs(n)<=1))throw Error('Geçersiz ses.')
    patch[q.id]={id:q.id,text:q.text,duration:pcm.length/rate,pcm}
  }
  if(Object.keys(patch).some(k=>library[k])&&!confirm('Yedekte bulunan cümleler mevcut kayıtların üzerine yazılsın mı?'))return
  activate(d,data.yaml,{...library,...patch})
  try{await persist(patch);notice('Yedek açıldı. '+Object.keys(patch).length+' kayıt içe aktarıldı.')}
  catch{notice('Yedek açık. Tarayıcıda kalıcı alan yok, kapatmadan önce yedekle.')}
})
$('wav').onclick=()=>{
  const pcm=mix(),buf=new ArrayBuffer(44+pcm.length*2),view=new DataView(buf)
  function word(at,text){for(const c of text)view.setUint8(at++,c.charCodeAt(0))}
  word(0,'RIFF');word(8,'WAVEfmt ');word(36,'data')
  for(const [offset,n] of [[4,buf.byteLength-8],[16,16],[24,rate],[28,2*rate],[40,pcm.length*2]])view.setUint32(offset,n,true)
  for(const [offset,n] of [[20,1],[22,1],[32,2],[34,16]])view.setUint16(offset,n,true)
  pcm.forEach((v,i)=>view.setInt16(44+2*i,Math.round(v*32767),true))
  download(fileName()+'.wav',buf,'audio/wav')
}
$('srt').onclick=()=>{
  function time(t){
    const n=Math.round(t*1000)
    return pad(Math.floor(n/3600000))+':'+clock((n%3600000)/1000)+','+String(n%1000).padStart(3,'0')
  }
  const lines=seq.list.map((q,i)=>(i+1)+'\n'+time(q.start)+' --> '+time(q.end)+'\n'+q.text+'\n')
  download(fileName()+'.srt',lines.join('\n'),'text/plain;charset=utf-8')
}
$('stopJob').onclick=()=>{cancel=true}
async function render(){
  const hasVoice=recorded()>0,hasMusic=config.enabled&&config.volume>0
  const channels=hasMusic?2:1,hasAudio=hasVoice||hasMusic
  if(hasVoice&&recorded()<seq.list.length&&!confirm('Eksik '+(seq.list.length-recorded())+' cümlede anlatım olmayacak. Devam edilsin mi?'))return
  stop();lock(true);cancel=false
  $('stopJob').hidden=$('stopJob').disabled=false
  let video,speech,error
  const onError=e=>{error=e},fps=24
  function check(){if(error)throw error;if(cancel)throw Error('İptal edildi.')}
  try{
    status('Video hazırlanıyor…')
    const cfg={codec:'avc1.420028',width:canvas.width,height:canvas.height,bitrate:5200000,framerate:fps,avc:{format:'avc'}}
    if(!window.VideoEncoder||!(await VideoEncoder.isConfigSupported(cfg)).supported)throw Error('H.264 desteği için güncel masaüstü Chrome veya Edge kullan.')
    let audioCfg,codec
    if(hasAudio){
      for(const type of ['mp4a.40.2','opus']){
        const candidate={codec:type,numberOfChannels:channels,sampleRate:rate,bitrate:hasMusic?192000:128000}
        if(window.AudioEncoder&&(await AudioEncoder.isConfigSupported(candidate)).supported){
          audioCfg=candidate;codec=type==='opus'?'opus':'aac';break
        }
      }
      if(!codec)throw Error('Tarayıcı ses kodlayıcısı yok. WAV indirebilir veya masaüstü Chrome kullanabilirsin.')
    }
    const target=new Mp4Muxer.ArrayBufferTarget()
    const mux=new Mp4Muxer.Muxer({target,video:{codec:'avc',width:canvas.width,height:canvas.height,frameRate:fps},
      ...(hasAudio?{audio:{codec,numberOfChannels:channels,sampleRate:rate}}:{}),fastStart:'in-memory',firstTimestampBehavior:'offset'})
    video=new VideoEncoder({output:(chunk,meta)=>mux.addVideoChunk(chunk,meta),error:onError})
    video.configure(cfg)
    if(hasAudio){
      const samples=hasVoice?mix():null,size=codec==='opus'?960:1024
      if(hasMusic)await audio()
      const stereo=hasMusic?Score.mixer(seq,musicConfig(),await getMusic(),samples):null
      const length=Math.ceil(seq.duration*rate)
      speech=new AudioEncoder({output:(chunk,meta)=>mux.addAudioChunk(chunk,meta),error:onError})
      speech.configure(audioCfg)
      for(let i=0;i<length;i+=size){
        check()
        const n=Math.min(length-i,size)
        const data=stereo?stereo(i,n):samples.subarray(i,i+n)
        const block=new AudioData({numberOfFrames:n,numberOfChannels:channels,format:'f32',sampleRate:rate,timestamp:Math.round(i*1e6/rate),data})
        speech.encode(block);block.close()
        while(speech.encodeQueueSize>64){await wait(5);check()}
      }
      await speech.flush();check()
    }
    const frames=Math.ceil(seq.duration*fps-1e-6)
    for(let i=0;i<frames;i++){
      check()
      Tech.draw(canvas,seq,i/fps,$('captions').checked)
      const frame=new VideoFrame(canvas,{timestamp:Math.round(i*1e6/fps),duration:Math.round(1e6/fps)})
      video.encode(frame,{keyFrame:i%(fps*2)===0});frame.close()
      if(i%12===0){
        status('MP4 hazırlanıyor  ·  %'+Math.floor(i*100/frames)+'  ·  '+clock(i/fps)+' / '+clock(Math.round(seq.duration)))
        await wait(0)
      }
      while(video.encodeQueueSize>7){await wait(6);check()}
    }
    await video.flush();check();mux.finalize()
    download(fileName()+'.mp4',target.buffer,'video/mp4')
    status('MP4 hazır. 1080p  ·  '+([hasVoice&&'Anlatım',hasMusic&&'Fon müziği',hasAudio&&codec.toUpperCase()].filter(Boolean).join('  ·  ')||'Sessiz video'))
  }catch(e){status(e.message)}
  finally{
    for(const encoder of [speech,video])if(encoder&&encoder.state!=='closed')encoder.close()
    $('stopJob').hidden=true
    lock(false);draw(pos)
  }
}
$('export').onclick=render
window.addEventListener('keydown',e=>{
  if(publication.opened()||e.ctrlKey||e.altKey||e.metaKey||e.repeat||!seq||e.target.matches('input,select,textarea'))return
  const key=e.key.toLowerCase()
  if(key==='r'&&!$('rec').disabled){e.preventDefault();$('rec').click()}
  else if(key==='escape'&&session)$('discard').click()
  else if(!pending&&['arrowleft','arrowright'].includes(key)){
    e.preventDefault();$(key==='arrowleft'?'prev':'next').click()
  }
})
window.addEventListener('beforeunload',event=>{
  if(pending){event.preventDefault();event.returnValue=''}
})
async function init(){
  lock(true)
  const text=$('source').textContent.trim()?$('source').textContent:await (await fetch('ai-002.yaml')).text()
  const d=parse(text)
  preset=d
  try{db=await openDB()}catch{}
  await document.fonts.load('800 102px Manrope')
  activate(d,text,await loadTakes(d.id),true)
  lock(false)
  publication.start()
  if(!db)notice('Tarayıcıya kalıcı kayıt kapalı, çalışmanı yedekle.')
}
init().catch(err=>status('Proje açılamadı. '+err.message))
})()
