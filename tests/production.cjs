// Run from the repository root with Node 20+. No network or browser required.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const R=require('../web/research.js');
const Stock=require('../web/stock.js');
const Mesh=require('../web/meshio.js');

const primary=R.citation({kind:'manual',source:'https://example.org/study',date:'2020-02-29',original:'Mesafe 384.400 kilometre ve oran %10.'});
assert.equal(R.citation({...primary,source:'data:text/html,test'}),null);
assert.equal(R.citation({...primary,source:'https://user:pass@example.org'}),null);
assert.equal(R.citation({...primary,date:'2021-02-29'}).date,'');
assert.deepEqual(R.warnings('384400 km ve yüzde 10',primary),[]);
assert.equal(R.warnings('Kayıt yok',null).length,1);
const [second]=R.papers({message:{items:[{DOI:'10.1234/abc',title:['Ölçüm'],abstract:'<jats:p>Mesafe 379.000 km olarak ölçüldü.</jats:p>',published:{'date-parts':[[2024,2,1]]}}]}});
assert.equal(second.date,'2024-02-01');
assert.equal(second.source,'https://doi.org/10.1234/abc');
assert(!second.original.includes('<'));
assert.match(R.warnings('384400 km',primary,second).join(' '),/İkinci kaynak.*379000/);
assert.match(R.warnings('Oran %12',primary).join(' '),/12 \/ 10/);
const page={title:'File:Moon.webm',imageinfo:[{
 size:3000,descriptionurl:'https://commons.wikimedia.org/wiki/File:Moon.webm',mime:'video/webm',
 url:'https://upload.wikimedia.org/wikipedia/commons/test.webm?tracking=0',
 extmetadata:{Artist:{value:'<b>Örnek</b>'},LicenseShortName:{value:'CC BY-SA 4.0'}}
}]};
const matches=()=>Stock.results({query:{pages:{1:page}}},true);
const [{stock,file}]=matches();
assert.equal(stock.artist,'Örnek');
assert.equal(stock.terms,'https://creativecommons.org/licenses/by-sa/4.0/');
assert.equal(file,'https://upload.wikimedia.org/wikipedia/commons/test.webm');
assert.equal(Stock.metadata({...stock,license:'CC BY-NC 4.0'}),null);
assert.equal(Stock.metadata({...stock,license:'CC BY-ND 4.0'}),null);
assert.equal(Stock.metadata({...stock,artist:''}),null);
assert.equal(Stock.metadata({...stock,source:'https://fake.example/wiki/File:Moon.webm'}),null);
page.imageinfo[0].size=40000000;assert.equal(matches().length,0);
page.imageinfo[0].size=3000;page.imageinfo[0].url='https://upload.wikimedia.org.example.org/file';
assert.equal(matches().length,0);
const sources=R.credits({scenes:[{baslik:'Test',reference:primary,comparison:second,stock}]});
for(const value of [stock.source,stock.terms,stock.artist,primary.source,second.date,second.original])assert(sources.includes(value));
assert(!sources.includes('Vikipedi yazarları'));
assert(!Stock.permitted('data:image/svg+xml;base64,abc'));
assert(Stock.permitted('data:video/webm;base64,abc'));
console.log('Kaynak, sayısal fark, atıf ve medya doğrulamaları geçti.');

const {parseObj}=Function(fs.readFileSync('web/model.js','utf8')+'\nreturn Model3D')();
function assembly(raw,stl){
 const parts=parseObj(raw);
 assert.equal(parts.length,stl?1:2);
 if(!stl)assert.deepEqual(parts.map(p=>p.name).sort(),['Pim','Taban']);
 const coords=raw.split('\n').filter(l=>l.startsWith('v ')).map(l=>l.split(' ').slice(1).map(Number));
 const range=[0,1,2].flatMap(k=>[Math.min(...coords.map(p=>p[k])),Math.max(...coords.map(p=>p[k]))]);
 [-1.5,1.5,0,1.25,-1,1].forEach((n,i)=>assert(Math.abs(n-range[i])<1e-5,range.toString()));
 assert.equal(raw.match(/^f /gm).length,24);
 if(!stl){
  const pin=parts.find(p=>p.name==='Pim');
  assert(Math.abs(pin.bounds[0][0]-.375)<1e-5);
  assert(Math.abs(pin.bounds[0][1]-.25)<1e-5)
 }
}
const model=ext=>new File([fs.readFileSync('examples/models/montaj.'+ext)],'montaj.'+ext);
(async()=>{
 for(const ext of ['glb','gltf','stl']){
  assembly(await Mesh.read(ext==='gltf'?[model(ext),model('bin')]:[model(ext)]),ext==='stl')
 }
 const old=await Mesh.read([new File([fs.readFileSync('Sehpa.obj')],'Sehpa.obj')]);
 assert.equal(parseObj(old).length,5);
 await assert.rejects(Mesh.read([model('gltf')]),/\.bin/);
 await assert.rejects(Mesh.read([new File(['broken'],'test.glb')]));
 const json=JSON.parse(await model('gltf').text());
 json.buffers[0].uri='https://example.org/file.bin';
 await assert.rejects(Mesh.read([new File([JSON.stringify(json)],'test.gltf')]),/\.bin/);
 if(process.argv[2])for(const ext of ['glb','gltf','stl','fbx']){
  assembly(fs.readFileSync(process.argv[2]+'/converted_'+ext+'.obj','utf8'),ext==='stl')
 }
 console.log('Ölçek, eksen, parça konumu, bozuk dosya ve OBJ testleri geçti.')
})().catch(err=>{console.error(err);process.exitCode=1});
