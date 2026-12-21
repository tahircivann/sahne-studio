'use strict';
async function scriptFromNotes(notes){
 const source=$('yamlText').value||await (await fetch('settings.yaml')).text();
 const config=Recipe.parse(source);
 const brief={...config.script,topic:'',notes};
 delete brief.model;delete brief.overrides;
 return post('ai',JSON.stringify({task:'script',ollama:config.ollama||{},brief}))
}
function wireWorkshop(){
 const dialog=$('workshop'),editor=$('yamlText'),picker=$('yamlObject'),list=$('yamlScene'),frame=$('yamlFrame');
 const actions=['yamlImport','yamlExample','yamlCapture','yamlPreview','yamlScript','yamlBuild','yamlSave'];
 const report=(message,error=false)=>{
  $('yamlReport').textContent=message;
  $('yamlReport').classList.toggle('error',error)
 };
 let active,doc,plan,serial=0,controller,undo,hasChanges=false;
 const staged=new Map();
 function lock(on){
  editor.readOnly=on;picker.disabled=on;
  for(const id of actions)$(id).disabled=on;
  $('yamlCancel').hidden=!on;
  $('yamlScript').disabled=on||!doc?.script;
  $('yamlBuild').disabled=on||!picker.value;
  $('yamlObj').disabled=on||!plan?.models.has(picker.value);
  $('yamlJson').disabled=$('yamlApply').disabled=$('yamlInsert').disabled=on||!active;
  $('yamlUndo').disabled=on||!undo;
 }
 function mode(){
  const local=!window.pack;
  $('yamlActions').hidden=!local;
  $('yamlMode').textContent=(local?'Ollama · '+(doc?.ollama?.model||'yerel varsayılan')+' · Üretilen metni ve parçaları kontrol et.':'Yerel yapay zekâ için masaüstü paketini kullan. Burada YAML düzenleyip modeli önizleyebilirsin.')+
   (window.pack&&(doc?.render?.fps===60||doc?.render?.resolution===2160)?' Tarayıcı çıktısı en fazla 1080p ve 30 fps.':'')
 }
 function invalidate(){
  serial++;active=null;plan=null;doc=null;staged.clear();
  list.replaceChildren();frame.getContext('2d').clearRect(0,0,frame.width,frame.height);
  $('yamlSize').textContent='';$('yamlOverlap').hidden=true;lock(false)
 }
 function options(current){
  const keep=picker.value;
  picker.replaceChildren();
  for(const id of Object.keys(current.models||{}))picker.add(new Option(id,id));
  if(Object.hasOwn(current.models||{},keep))picker.value=keep;
  if(!picker.options.length)picker.add(new Option('Model yok',''))
 }
 function draw(){
  if(!active)return;
  const i=+list.value,s=active.scenes[i],m=plan.models.get(picker.value);
  const localTime=s.sure*+$('yamlSeek').value/100;
  const resolution=active.ratio==='tall'?[540,960]:[960,540];
  [frame.width,frame.height]=resolution;
  const existing=images.get(s.pic);
  if(staged.has(s.pic))images.set(s.pic,staged.get(s.pic));
  try{paint(frame,active,localTime,i)}
  finally{if(s.pic&&!existing)images.delete(s.pic);else if(existing)images.set(s.pic,existing)}
  const id=doc.scenes?.[i]?.model||doc.defaults?.model||(!doc.scenes?.length?Object.keys(doc.models||{})[i]:null);
  const mesh=plan.models.get(id);
  $('yamlSize').textContent=mesh?[id,mesh.parts+' parça',mesh.faces+' üçgen',
   mesh.size.map(n=>Number(n.toFixed(5))).join(' × ')+' '+mesh.unit].join(' · '):
   active.scenes.length+' sahne · '+fmt(plan.duration)+' sn';
  const conflicts=mesh?.overlaps||[];
  $('yamlOverlap').hidden=!conflicts.length;
  $('yamlOverlap').textContent=conflicts.length?'Olası çakışma ('+conflicts.length+') • '+conflicts.slice(0,3).join(', ')+'. Parça sınırlarını kontrol et.':'';
  $('yamlObj').disabled=!m||!!controller
 }
 function selectModel(){
  if(!active)return;
  const i=doc.scenes?.findIndex(s=>(s.model||doc.defaults?.model)===picker.value)??-1;
  if(i>=0)list.value=i;
  else if(!doc.scenes?.length)list.value=picker.selectedIndex;
  else{
   const mesh=plan.models.get(picker.value);
   if(!mesh){report('Bu model için parts ekle veya 3D üret.');return}
   report('Bu modeli önizlemek için scenes listesinde model: '+picker.value+' kullan.');return
  }
  draw()
 }
 picker.onchange=()=>{selectModel();lock(!!controller)};
 list.onchange=()=>{
  const id=doc?.scenes?.[+list.value]?.model||doc?.defaults?.model||(!doc?.scenes?.length?Object.keys(doc?.models||{})[+list.value]:null);
  if(id)picker.value=id;draw()
 };
 $('yamlSeek').oninput=draw;
 async function preview(msg){
  invalidate();const ticket=serial;
  try{
   doc=Recipe.parse(editor.value);options(doc);mode();
   const compiled=Recipe.compile(doc),candidate=validate(compiled.project);
   for(const scene of candidate.scenes){
    if(scene.pic&&!images.has(scene.pic)&&!staged.has(scene.pic)){
     const image=await Stock.decode(scene.pic);
     if(ticket!==serial)return false;
     staged.set(scene.pic,image)
    }
   }
   if(ticket!==serial)return false;
   plan=compiled;active=candidate;
   for(const [i,s] of active.scenes.entries())list.add(new Option((i+1)+' · '+s.baslik,i));
   const first=doc.scenes?.[0]?.model;if(first)picker.value=first;
   draw();
   report(msg||'Önizleme hazır. Açık proje henüz değişmedi.');return true
  }catch(e){
   if(ticket===serial){active=null;plan=null;report(e.message,true)}
   return false
  }finally{if(ticket===serial)lock(!!controller)}
 }
 async function replace(text,msg){
  if(text.length>4500000)throw Error('YAML çok büyük. Medya içeren projeni .sahne olarak indir.');
  if(text!==editor.value&&editor.value)undo=editor.value;
  editor.value=text;hasChanges=false;return preview(msg)
 }
 const ask=()=>!hasChanges||confirm('YAML düzenlemesini değiştireceksin. Devam edilsin mi?');
 async function readDefault(sample=false){
  if(window.pack)return window.pack.recipe;
  const res=await fetch(sample?'studio.yaml':'settings.yaml');
  if(!res.ok)throw Error('YAML dosyası okunamadı. Yeni dosya seç.');
  return await res.text()
 }
 $('yamlOpen').onclick=async()=>{
  stop();dialog.showModal();mode();lock(false);
  try{
   if(!editor.value)await replace(await readDefault());
   else if(!active)await preview();
   else draw()
  }catch(e){report(e.message,true)}
 };
 $('yamlModel').onclick=()=>$('yamlOpen').click();
 $('yamlExample').onclick=async()=>{
  if(ask())try{await replace(await readDefault(true))}catch(e){report(e.message,true)}
 };
 $('yamlCapture').onclick=async()=>{
  if(!ask())return;
  try{
   const {scenes,version,render,...project}=p;
   const source=Recipe.dump({version:1,project,render:{resolution:+$('resolution').value,fps:+$('fps').value},scenes});
   await replace(source,'Proje kopyalandı. Gömülü sesler ve görseller YAML içinde bulunabilir.')
  }catch(e){report(e.message,true)}
 };
 $('yamlUndo').onclick=async()=>{if(undo)await replace(undo,'Önceki YAML geri alındı.')};
 $('yamlImport').onclick=()=>$('yamlFile').click();
 $('yamlFile').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file||!ask())return;
  try{
   if(file.size>5000000)throw Error('Dosya çok büyük. Medya içeren projeler için .sahne kullan.');
   await replace(await file.text())
  }catch(err){report(err.message,true)}
 };
 editor.oninput=()=>{
  invalidate();hasChanges=true;
  try{doc=Recipe.parse(editor.value);options(doc);mode();lock(false)}catch{}
  report('Değişiklikleri görmek için Önizle’ye bas.')
 };
 $('yamlPreview').onclick=()=>preview();
 $('yamlSave').onclick=()=>{
  dl('studio.yaml',new Blob([editor.value],{type:'application/yaml;charset=utf-8'}));hasChanges=false
 };
 $('yamlJson').onclick=()=>{
  if(active)dl('proje.json',new Blob([JSON.stringify(plan.project,null,2)],{type:'application/json'}))
 };
 $('yamlObj').onclick=()=>{
  const model=plan?.models.get(picker.value);
  if(model)dl(picker.value+'.obj',new Blob([model.obj],{type:'text/plain;charset=utf-8'}))
 };
 $('yamlApply').onclick=async()=>{
  if(!active||!confirm('Açık proje, önizlediğin '+active.scenes.length+' sahneyle değiştirilsin mi?'))return;
  try{await load(active);dialog.close();toast('YAML projesi açıldı.')}catch(e){report(e.message,true)}
 };
 $('yamlInsert').onclick=()=>{
  if(!active||p.scenes.length>=80)return report('Projede en fazla 80 sahne olabilir.',true);
  const s=active.scenes[+list.value];
  if(total()+s.sure>600)return report('Çıktı sınırı 10 dakika.',true);
  if(!confirm('“'+s.baslik+'” seçili sahneden sonra eklensin mi?'))return;
  if(staged.has(s.pic))images.set(s.pic,staged.get(s.pic));
  insert(structuredClone(s));dialog.close()
 };
 function cancel(){controller?.abort();controller=null;lock(false)}
 dialog.onclose=cancel;$('yamlCancel').onclick=cancel;
 async function generate(task){
  if(controller||window.pack)return;
  const token=controller=new AbortController(),id=picker.value,original=editor.value;
  lock(true);report('Yerel model çalışıyor. Donanıma göre birkaç dakika sürebilir.');
  try{
   const before=Recipe.parse(original),payload=Recipe.request(before,task,id);
   const res=await fetch('/ai',{method:'POST',headers:{'X-Sahne':'1','Content-Type':'application/json'},
    body:JSON.stringify(payload),signal:token.signal});
   if(!res.ok)throw Error('Yerel sunucuya ulaşılamadı.');
   const result=await res.json();
   if(result.error)throw Error(result.error);
   if(token.signal.aborted||editor.value!==original)return;
   const next=Recipe.merge(before,task,id,result);
   const output=Recipe.dump(next);
   Recipe.parse(output);
   // A script may refer to a model which still has to be generated.
   const pending=(next.scenes?.length?next.scenes:Object.keys(next.models||{}).map(model=>({model}))).some(s=>{
    const ref=s.model??next.defaults?.model;
    return ref&&Object.hasOwn(next.models||{},ref)&&!next.models[ref].parts
   });
   if(!pending)validate(Recipe.compile(next).project);
   await replace(output,'Üretim tamamlandı. Taslağı kontrol et. Projen henüz değişmedi.');
   hasChanges=true;
   if(pending)report('Taslak hazır. Önizleme için eksik 3D modelleri üret veya parts gir.');
   if(task==='model'&&active){picker.value=id;selectModel()}
  }catch(e){
   if(!token.signal.aborted)report(e.message+' YAML ve açık proje korundu.',true)
  }finally{
   if(controller===token){controller=null;lock(false)}
   if(token.signal.aborted)report('Üretim isteği iptal edildi.')
  }
 }
 $('yamlScript').onclick=()=>generate('script');$('yamlBuild').onclick=()=>generate('model');
 $('resolution').onchange=$('fps').onchange=()=>{$('timelineFps').textContent=$('fps').value+' fps';p.render={resolution:+$('resolution').value,fps:+$('fps').value};saveSoon()}
}
