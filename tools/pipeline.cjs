#!/usr/bin/env node
'use strict';
const fs=require('node:fs'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const {parseArgs}=require('node:util');
const Recipe=require('../web/recipe.js');

function generate(data){
 const win=process.platform==='win32';
 const r=spawnSync(process.env.SAHNE_PYTHON||(win?'py':'python3'),
  [...(win&&!process.env.SAHNE_PYTHON?['-3']:[]),path.join(__dirname,'assistant_local.py')],
  {input:JSON.stringify(data),encoding:'utf8',maxBuffer:1024*1024,env:{...process.env,PYTHONUTF8:'1'}});
 if(r.error)throw r.error;
 if(r.status!==0)throw Error(r.stderr.trim()||'Ollama isteği başarısız oldu.');
 return JSON.parse(r.stdout)
}
function main(){
 const {values,positionals}=parseArgs({allowPositionals:true,options:{
  out:{type:'string'},generate:{type:'string',default:'none'},id:{type:'string'},check:{type:'boolean'}
 }});
 const task=values.generate;
 if(positionals.length!==1||!['none','script','model','all'].includes(task)||(!values.out&&!values.check))
  throw Error('node tools/pipeline.cjs proje.yaml [--generate script|model|all] [--id ad] --out output/bolum veya --check');
 if(values.check&&task!=='none')throw Error('Kontrol modunda üretim yapılmaz.');
 let doc=Recipe.parse(fs.readFileSync(positionals[0],'utf8'));
 if(!values.check&&fs.existsSync(values.out))throw Error('Çıktı klasörü zaten var. Yeni bir ad gir.');
 if(values.id&&(!['model','all'].includes(task)||!Object.hasOwn(doc.models||{},values.id)))
  throw Error('--id için --generate model veya all ile tanımlı bir model adı kullan.');
 const ids=values.id?[values.id]:Object.keys(doc.models||{});
 if(task==='model'&&!ids.length)throw Error('Önce models alanını tanımla.');
 if(task==='model'||task==='all'){
  for(const id of ids){
   if(task==='all'&&!doc.models?.[id]?.prompt)continue;
   console.log('3D üretiliyor • '+id);
   doc=Recipe.merge(doc,'model',id,generate(Recipe.request(doc,'model',id)))
  }
 }
 if(task==='script'||(task==='all'&&doc.script)){
  console.log('Senaryo üretiliyor');
  doc=Recipe.merge(doc,'script',null,generate(Recipe.request(doc,'script')))
 }
 const {project,models,duration}=Recipe.compile(doc);
 console.log(project.scenes.length+' sahne • '+duration+' sn');
 for(const [id,m] of models)console.log(id+' • '+m.parts+' parça • '+m.faces+' üçgen • '+m.size.join(' × ')+' '+m.unit);
 for(const [id,m] of models)if(m.overlaps.length)
  console.warn(id+' • Olası çakışma ('+m.overlaps.length+') • '+m.overlaps.slice(0,3).join(', '));
 if(values.check)return;
 const yaml=Recipe.dump(doc);
 Recipe.parse(yaml);
 fs.mkdirSync(values.out,{recursive:true});
 const write=(name,body)=>fs.writeFileSync(path.join(values.out,name),body,{flag:'wx'});
 write('studio.yaml',yaml);
 write('proje.sahne',JSON.stringify(project));
 for(const [id,m] of models)write(id+'.obj',m.obj);
 console.log('Hazır • '+values.out)
}
try{main()}catch(e){console.error(e.message);process.exitCode=1}
