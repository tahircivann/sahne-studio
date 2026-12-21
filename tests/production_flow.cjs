// Optional UI integration test. Install jsdom 26 outside the runtime.
const {JSDOM}=require('jsdom');
const fs=require('node:fs');
const assert=require('node:assert/strict');

const snapshots=new Map(),calls=[];
let active='Mevcut proje',exportsStarted=0;
function transaction(){
 return {objectStore:()=>({
  get(key){
   const req={result:structuredClone(snapshots.get(key))};
   queueMicrotask(()=>req.onsuccess());return req
  },
  put(data,key){snapshots.set(key,structuredClone(data))}
 })}
}
async function open(){
 const {window:w}=new JSDOM(fs.readFileSync('web/index.html','utf8'),{runScripts:'outside-only'});
 const $=id=>w.document.getElementById(id);
 w.HTMLDialogElement.prototype.showModal=function(){this.open=true};
 w.HTMLDialogElement.prototype.close=function(){this.open=false;this.onclose?.()};
 Object.assign(w,{
  $,db:{transaction},cap:{espeak:true},confirm:()=>true,AbortSignal,AbortController,
  audio:()=>({resume:async()=>{}}),empty:()=>({}),base:()=>({}),duration:()=>10,
  Voice:{prepare:async()=>({original:3,buffer:{duration:3}})},asData:async s=>s,
  post:async(_,raw)=>{
   calls.push(JSON.parse(raw).text);
   if(calls.length===2)throw Error('Ses kesildi');
   return 'data:audio/wav;base64,AAAA'
  },
  load:async obj=>{active=obj},
  webLink:(name,href)=>{const a=w.document.createElement('a');a.textContent=name;a.href=href;return a}
 });
 const code=['research','producer'].map(k=>fs.readFileSync('web/'+k+'.js','utf8')).join('\n');
 await w.eval(code+'\nwireProducer(()=>{})');
 $('start').onclick=()=>exportsStarted++;
 $('openProducer').click();
 return {$,close:()=>w.close()}
}
(async()=>{
 const first=await open(),a=first.$;
 a('topic').value='Deneme';
 for(const [text,link] of [['Alan 31 km','a'],['Alan 44 km','b'],['Kullanılmayan kaynak','c']]){
  a('addNote').click();a('manualText').value=text;
  a('manualURL').value='https://example.org/'+link;
  a('manualDate').value='2024-12-01';a('insertNote').click()
 }
 a('sourceRows').querySelectorAll('input')[2].click();
 a('toPlan').click();
 const secondary=a('scenePlan').querySelector('select');
 secondary.selectedIndex=1;secondary.onchange();
 assert.match(a('scenePlan').querySelector('.warning').textContent,/31 \/ 44/);
 a('toProduce').click();await a('makeVideo').onclick();
 assert.equal(active,'Mevcut proje');assert.equal(exportsStarted,0);
 assert.match(a('prodStatus').textContent,/Ses kesildi/);
 first.close();
 const second=await open(),b=second.$;
 assert(!b('produceStep').hidden);
 await b('makeVideo').onclick();
 assert.equal(active.scenes.length,2);
 assert.equal(active.scenes[0].comparison.source,'https://example.org/b');
 assert(!JSON.stringify(active).includes('Kullanılmayan'));
 assert.deepEqual(calls,['Alan 31 km','Alan 44 km','Alan 44 km']);
 assert.equal(exportsStarted,1);
 b('openProducer').click();b('goSources').click();b('clearDraft').click();
 assert.equal(snapshots.get('production-v1').rows.length,0);
 assert.equal(active.scenes.length,2);
 second.close();console.log('Seçim, ikinci kaynak, yeniden açma, ses kurtarma ve taslak silme testi geçti.')
})().catch(err=>{console.error(err);process.exitCode=1});
