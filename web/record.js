'use strict';
let auditioner=null,activeTake=null,voiceRefresh=0;
function silenceTake(){
 if(auditioner){try{auditioner.stop()}catch{}auditioner=null}
 if('speechSynthesis' in window)window.speechSynthesis.cancel()
}
async function previewTake(raw){
 stop();const s=cur();if(!s.voice)return;
 try{
  await audio().resume();
  const data=await Voice.prepare(s,raw);silenceTake();
  const source=audio().createBufferSource(),gain=audio().createGain();
  source.buffer=data.buffer;gain.gain.value=raw?1:s.volumeV/100;source.connect(gain);gain.connect(audio().destination);
  auditioner=source;source.start()
 }catch(e){fail(e)}
}
function refreshVoice(){
 const s=cur(),id=++voiceRefresh;
 $('voiceTools').hidden=!s.voice;
 $('duck').checked=p.duck!==false;
 for(let k of ['enhance','volumeV','inV','outV','delay'])if(k==='enhance')$(k).checked=s[k];else $(k).value=s[k]||0;
 $('volumeVV').textContent='%'+s.volumeV;
 $('voiceInfo').textContent=s.voice?'Ses inceleniyor…':'Kayıt veya dosya ekleyince süre sese göre ayarlanır.';
 $('whisper').hidden=!cap.whisper||!s.voice;
 $('editCues').hidden=!s.cues?.length;
 $('language').value=s.lang||'tr';
 if(s.voice)Voice.prepare(s).then(d=>{
  if(id!==voiceRefresh)return;
  $('voiceInfo').textContent=d.empty?'Konuşma seviyesi çok düşük. Mikrofonu kontrol et.':
   'Kayıt '+fmt(d.original)+' sn  ·  Düzenlenen '+fmt(d.buffer.duration)+' sn  ·  '+(d.gain>0?'+':'')+fmt(d.gain)+' dB'+(d.fixed?'  ·  '+d.fixed+' kısa kesinti onarıldı':'')+(d.buffer.duration+s.delay>s.sure+.02?' • Ses sahneyi aşıyor. Süreyi eşitle.':'')
 }).catch(e=>{if(id===voiceRefresh)$('voiceInfo').textContent=e.message})
}
async function fitVoice(s){
 const d=await Voice.prepare(s);
 s.sure=Math.min(60,Math.max(1,Math.ceil((d.buffer.duration+s.delay+.2)*10)/10));
 if(s===cur()){setup();jump(idx)}saveSoon()
}
for(const k of ['enhance','volumeV','delay','inV','outV']){
 $(k).onchange=async()=>{
  stop();let s=cur(),old=s[k],el=$(k);
  s[k]=k==='enhance'?el.checked:clip(+el.value,+el.min,+el.max);
  if(!s.voice){saveSoon();return}
  try{
   const buf=await decode(s.voice);
   if(s.inV>=buf.duration||(s.outV&&s.outV<=s.inV))throw Error('Kesim aralığı kayıt süresine uymuyor.');
   if(['enhance','inV','outV'].includes(k))s.cues=[];
   if(k==='enhance')await fitVoice(s);
   refreshVoice();saveSoon();waveform()
  }catch(e){s[k]=old;refreshVoice();fail(e)}
 }
}
$('volumeV').oninput=e=>$('volumeVV').textContent='%'+e.target.value;
$('duck').onchange=()=>{stop();p.duck=$('duck').checked;saveSoon()};
$('before').onclick=()=>previewTake(true);$('after').onclick=()=>previewTake(false);
$('fit').onclick=()=>fitVoice(cur()).catch(fail);
$('voiceTrack').onclick=async()=>{
 stop();
 if(!p.scenes.some(s=>s.voice))return toast('Önce en az bir sahneye ses ekle.');
 const button=$('voiceTrack');button.disabled=true;
 try{dl(p.title+'-anlatim.wav',new Blob([wav(await mixed(false))],{type:'audio/wav'}))}
 catch(e){fail(e)}finally{button.disabled=false}
};
$('voiceSave').onclick=async()=>{try{const d=await Voice.prepare(cur());dl('sahne-'+(idx+1)+'.wav',new Blob([wav(d.buffer)],{type:'audio/wav'}))}catch(e){fail(e)}};
$('language').onchange=e=>{cur().lang=e.target.value;saveSoon()};
$('pronounce').onclick=()=>{
 stop();if(!('speechSynthesis' in window))return toast('Tarayıcı konuşma sentezini desteklemiyor.');
 let s=cur(),lang=s.lang==='pl'?'pl-PL':'tr-TR',v=speechSynthesis.getVoices().find(v=>v.lang.toLowerCase().startsWith(lang.slice(0,2))&&v.localService);
 if(!v)return toast('Cihazda bu dilin yerel sesi yok. Kayıt veya ses dosyası kullan.');
 const u=new SpeechSynthesisUtterance(s.speech||s.baslik);u.rate=.86;u.lang=lang;u.voice=v;speechSynthesis.speak(u)
};
if('speechSynthesis'in window)speechSynthesis.getVoices();
$('record').onclick=async()=>{
 if(activeTake)return;
 stop();
 const s=cur(),dialog=$('recording'),take=activeTake={cancel:false},chunks=[];
 let stream,m,id,input,started,pausedAt,pausedMs=0;
 const close=()=>{
  cancelAnimationFrame(id);input?.disconnect();stream?.getTracks().forEach(x=>x.stop());
  if(activeTake===take){activeTake=null;dialog.close()}
 };
 const end=(discard=false)=>{
  take.cancel=discard;
  if(m&&m.state!=='inactive')m.stop();else close()
 };
 $('recDiscard').onclick=()=>end(true);dialog.oncancel=e=>{e.preventDefault();end(true)};
 $('recText').textContent=s.speech||s.baslik+' '+s.metin;
 $('recTime').textContent='00:00.0';$('recStatus').textContent='Mikrofon izni bekleniyor…';
 $('recKeep').disabled=$('recPause').disabled=true;$('recLevel').value=0;
 $('recPause').textContent='Duraklat';dialog.showModal();
 try{
  if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder)throw Error('Bu tarayıcıda mikrofon yok. Ses dosyası yükleyebilirsin.');
  await audio().resume();
  stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:false,channelCount:1}});
  if(take.cancel){close();return}
  const analyser=audio().createAnalyser();analyser.fftSize=1024;
  input=audio().createMediaStreamSource(stream);input.connect(analyser);
  const samples=new Float32Array(1024);
  m=new MediaRecorder(stream,{audioBitsPerSecond:160000});
  m.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
  m.onerror=()=>{take.cancel=true;close();toast('Ses kaydı kesildi.')};
  m.onstop=async()=>{
   close();if(take.cancel||!chunks.length)return;
   try{await setVoice(s,new Blob(chunks,{type:m.mimeType||chunks[0].type}))}catch(e){fail(e)}
  };
  m.start(500);started=performance.now();
  $('recKeep').disabled=$('recPause').disabled=false;
  $('recKeep').onclick=()=>end();
  $('recPause').onclick=()=>{
   if(m.state==='recording'){m.pause();pausedAt=performance.now();$('recPause').textContent='Devam et'}
   else if(m.state==='paused'){pausedMs+=performance.now()-pausedAt;pausedAt=0;m.resume();$('recPause').textContent='Duraklat'}
  };
  function tick(){
   if(activeTake!==take)return;
   const sec=((pausedAt||performance.now())-started-pausedMs)/1000;
   if(sec>=58){end();return}
   analyser.getFloatTimeDomainData(samples);
   let level=0;for(let v of samples)level=Math.max(level,Math.abs(v));
   $('recTime').textContent=fmtTime(sec);$('recLevel').value=pausedAt?0:Math.sqrt(level);
   $('recStatus').textContent=pausedAt?'Duraklatıldı':level>.97?'Ses çok yüksek':sec>1&&level<.004?'Ses bekleniyor':'Kayıt sürüyor';
   id=requestAnimationFrame(tick)
  }tick()
 }catch(e){close();toast(e.name==='NotAllowedError'?'Mikrofon izni verilmedi. Ses yükle seçeneğini kullanabilirsin.':e.message)}
};
