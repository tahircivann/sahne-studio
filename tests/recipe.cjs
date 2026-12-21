'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const Recipe=require('../web/recipe.js');
const Model3D=Function(fs.readFileSync('web/model.js','utf8')+'\nreturn Model3D')();
const input=Recipe.parse(fs.readFileSync('web/studio.yaml','utf8'));
const original=Recipe.dump(input);
const {project,models,duration}=Recipe.compile(input);
assert.equal(duration,18);assert.equal(project.scenes.length,3);
assert.deepEqual(project.render,{resolution:1080,fps:30});
const obj=models.get('fener');
assert.deepEqual(obj.size,[4,10,4]);assert.equal(obj.faces,448);
const reopened=JSON.parse(JSON.stringify(project));
for(const scene of reopened.scenes){
 assert.equal(scene.tip,'model');assert.equal(scene.obj,obj.obj);
 const parts=Model3D.parseObj(scene.obj);
 assert.deepEqual(parts.map(p=>p.name),['Taban','Kule','Fener','Çatı']);
 assert.deepEqual(parts[0].color,[100/255,116/255,139/255]);
 assert.equal(parts[0].bounds[1][1],parts[1].bounds[0][1]);
 assert.equal(parts.map(p=>p.data.length/18).reduce((a,b)=>a+b),obj.faces)
}
assert.deepEqual(Recipe.parse(original),input);
const other=Recipe.parse(`version: 1
project: {title: Yapı, ratio: tall, volume: 0}
render: {resolution: 720, fps: 60}
defaults: {sure: 5, lang: pl}
models:
  a:
    scale: 2
    layout: stack-x
    gap: 0.5
    parts:
      - {name: Kutu, shape: box, size: [4, 2, 1], rotation: [0, 0, 90]}
      - {name: Top, shape: sphere, size: [2, 2, 2]}
  b:
    parts: [{name: Silindir, shape: cylinder, size: [1, 2, 1]}]
scenes:
  - {model: a}
  - {model: b, sure: 4}
  - {tip: code, baslik: Sonuç, code: 'print(12)'}
`);
const result=Recipe.compile(other);
assert.deepEqual(result.models.get('a').size,[9,8,4]);
assert.equal(result.models.size,2);assert.equal(result.duration,14);
assert.equal(result.project.scenes[2].lang,'pl');
assert.equal(result.project.render.fps,60);
assert.equal(result.project.volume,0);
const script=Recipe.request(input,'script');
assert.equal(script.ollama.seed,42);
assert(!('overrides' in script.brief||'model' in script.brief));
const model=Recipe.request(input,'model','fener');
assert(!('parts' in model.brief||'notes' in model.brief));
const next=Recipe.merge(input,'script',null,{title:'Başlık',scenes:[{baslik:'Bir',sure:7}]});
assert.equal(Recipe.compile(next).project.scenes[0].hareket,'assemble');
assert.equal(Recipe.dump(input),original);
assert.throws(()=>Recipe.merge(input,'model','fener',{parts:[{name:'a',shape:'program'}]}));
assert.equal(Recipe.dump(input),original);
for(const invalid of ['version: 3','version: 1\nversion: 1','version: 1\nproject: &x {brand: x}\ndefaults: *x',
 'version: 1\n__proto__: {}','version: 1\nscript: {count: 0}','version: 1\nollama: {url: http://example.com}',
 'version: 1\nollama: {model: test-cloud}','version: 1\nscenes: !!js/function "bad"',
 'version: 1\nscenes: [{model: yok}]','version: 1\nscenes: [{baslik: X, keys: [{at: 2}]}]',
 'version: 1\nmodels: {a: {parts: [{shape: box, name: X, size: [1, 2, -3]}]}}']){
 assert.throws(()=>Recipe.compile(Recipe.parse(invalid)),invalid)
}
const run=(...args)=>spawnSync(process.execPath,['tools/pipeline.cjs','examples/deniz-feneri.yaml',...args],{encoding:'utf8'});
assert.equal(run('--check').status,0);
assert.match(run('--out','examples').stderr,/zaten var/);
assert.match(run('--generate','all','--id','yok','--out','output/test-yok').stderr,/--id/);
const table=Recipe.parse(fs.readFileSync('examples/sehpa.yaml','utf8')).models.sehpa;
assert.deepEqual(Recipe.geometry(table).overlaps,[]);
table.parts[0].at[1]=.15;
assert.equal(Recipe.geometry(table).overlaps.length,4);
console.log('YAML, OBJ, sahne geçişi ve çevrimdışı CLI kontrolleri geçti.');
