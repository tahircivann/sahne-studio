// Optional DOM integration test, using jsdom 26 as in production_flow.cjs.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {JSDOM}=require('jsdom');
const {window:w}=new JSDOM(fs.readFileSync('web/index.html','utf8'),{runScripts:'outside-only'});
const $=id=>w.document.getElementById(id);
const sample=fs.readFileSync('web/studio.yaml','utf8');
let approved=false,applied,inserted,reply;
w.HTMLDialogElement.prototype.showModal=function(){this.open=true};
w.HTMLDialogElement.prototype.close=function(){this.open=false;this.onclose?.()};
w.HTMLCanvasElement.prototype.getContext=()=>({clearRect(){}});
Object.assign(w,{
 $,stop(){},paint(){},validate:x=>x,images:new Map(),fmt:String,
 p:{scenes:[]},total:()=>0,toast(){},confirm:()=>approved,
 insert:s=>{inserted=s},load:async p=>{applied=p},
 fetch:async path=>({ok:true,text:async()=>sample,json:async()=>reply}),
 AbortController,structuredClone
});
w.eval(['jsyaml','recipe','workshop'].map(f=>fs.readFileSync('web/'+f+'.js','utf8')).join('\n;\n')+'\nwireWorkshop()');
(async()=>{
 await $('yamlOpen').onclick();
 assert.match($('yamlSize').textContent,/448 üçgen/);
 assert.equal($('yamlApply').disabled,false);
 $('yamlInsert').click();await $('yamlApply').onclick();
 assert.equal(inserted,undefined);assert.equal(applied,undefined);
 for(reply of [{error:'Model bulunamadı.'},{parts:[]},{parts:[{shape:'invalid'}]}]){
  await $('yamlBuild').onclick();
  assert.equal($('yamlText').value,sample);
  assert.equal($('yamlReport').classList.contains('error'),true)
 }
 reply={parts:[{name:'Gövde',shape:'cylinder',size:[2,5,2],at:[0,0,0]}]};
 await $('yamlBuild').onclick();
 assert.match($('yamlSize').textContent,/1 parça/);
 assert.equal(inserted,undefined);assert.equal(applied,undefined);
 approved=true;$('yamlInsert').click();
 assert.match(inserted.obj,/Gövde/);
 await $('yamlOpen').onclick();
 await $('yamlUndo').onclick();
 assert.equal($('yamlText').value,sample);
 $('yamlText').value='version: 1\nscenes: [broken';$('yamlText').oninput();
 await $('yamlPreview').onclick();assert($('yamlApply').disabled);assert($('yamlInsert').disabled);
 $('yamlText').value=fs.readFileSync('examples/sehpa.yaml','utf8');$('yamlText').oninput();
 await $('yamlPreview').onclick();await $('yamlApply').onclick();
 assert.equal(applied.scenes.length,2);assert.equal(applied.ratio,'tall');
 assert.match(applied.scenes[0].obj,/Tabla/);
 w.pack={recipe:sample};await $('yamlOpen').onclick();
 assert($('yamlActions').hidden);assert(!$('yamlPreview').disabled);
 console.log('YAML atölyesi, onay, hatalı yanıt, geri alma ve taşınabilir sürüm kontrolleri geçti.')
})().catch(err=>{console.error(err);process.exitCode=1}).finally(()=>w.close());
