const assert=require('node:assert/strict');
const fs=require('node:fs');
const Voice=require('../web/audio.js');
const rate=16000, samples=new Float32Array(2*rate);
for(let i=rate/2;i<1.5*rate;i++)samples[i]=.04*Math.sin(i*.22);
const raw=samples.slice(), result=Voice.analyse(samples,rate);
assert.deepEqual(raw,samples);
assert(result.trim>.6 && result.trim<.8 && result.gain>0);
assert(Voice.analyse(new Float32Array(rate),rate).empty);
// A quiet microphone is raised by up to 24 dB.
const quiet=new Float32Array(2*rate);
for(let i=rate/2;i<1.5*rate;i++)quiet[i]=.003*Math.sin(i*.22);
assert(Math.abs(Voice.analyse(quiet,rate).gain-20*Math.log10(16))<.01);
const music=new Float32Array(samples.length).fill(1);
Voice.duck(samples,music,160,rate);
assert(music[0]===1 && music[rate]<.3 && music.at(-1)>music[rate]);
const code=['motion','model','workspace'].map(f=>fs.readFileSync('web/'+f+'.js','utf8')).join('\n');
const {Motion,Model3D,srtText,droneProject}=Function('Voice',`
const clip=(x,l=0,h=1)=>Math.max(l,Math.min(x,h));
const offset=(p,i)=>p.scenes.slice(0,i).reduce((a,s)=>a+s.sure,0);
${code}
return {Motion,Model3D,srtText,droneProject}`)(Voice);
const keys=[0,1].map(at=>({at,x:100*at,y:0,yaw:25,zoom:100}));
const s=Model3D.readProps({keys,section:'Z',plane:-10});
assert.equal(Motion.pose(s,.25).x,15.625);
assert.equal(Motion.pose({...s,linear:true},.25).x,25);
assert.deepEqual(Model3D.readProps(JSON.parse(JSON.stringify(s))),s);
assert.equal(Model3D.parseObj(JSON.parse(fs.readFileSync('web/blender.sahne')).scenes[0].obj).length,14);
const render=t=>{
 const positions=[];
 const ctx=new Proxy({arc:(x,y)=>positions.push([x,y]),createRadialGradient:()=>({addColorStop(){}})},{get:(target,k)=>target[k]||(()=>{})});
 Motion.particles(ctx,{balls:4,gravity:9.81,elastic:80},t,0,0,'#000000');
 return positions
};
const frame=render(1.3);
assert.notDeepEqual(render(3),frame);
assert.deepEqual(render(1.3),frame);
const project={scenes:[{sure:3,delay:.25,cues:[{start:0,end:1,text:'Merhaba'},{start:.4,end:4,text:'Dünya'}]}]};
assert.match(srtText(project),/00:00:01,250 --> 00:00:03,000/);
console.log('Ses, altyazı, kamera, Blender modeli ve fizik testleri geçti.');
const Producer=require('../web/producer.js');
const found=Producer.rows({query:{pages:{a:{title:'Ay',lastrevid:15,extract:'Ay, Dünya’nın doğal uydusudur. Bu cümle de ayrı bir sahne olabilir.',revisions:[{timestamp:'2026-01-01T00:00:00Z'}]}}}});
assert.equal(found.length,2);
assert.equal(found[0].date,'2026-01-01');
assert.equal(Producer.citation({source:'javascript:bad'}),null);
assert(Producer.searchUrl('Ay & Dünya',true).includes('titles=Ay+%26+D%C3%BCnya'));
const take=new Float32Array(5000);
for(let start of [0,2000,4000])take.fill(.1,start,start+1000);
assert.deepEqual(Producer.split(take,1000,3),[[0,1500],[1500,3500],[3500,5000]]);
assert.throws(()=>Producer.split(take,1000,4));
assert(Producer.credits({scenes:[{speech:'Merhaba',reference:found[0]}]}).includes('oldid=15'));
console.log('Kaynak, atıf ve ses bölme testleri geçti.');
const drone=droneProject(JSON.parse(fs.readFileSync('web/esp32.json','utf8')));
assert.equal(drone.scenes.length,13);
for(const scene of drone.scenes){
 assert.equal(scene.voice,undefined);
 assert.ok(Model3D.parseObj(scene.obj).length>0);
}
console.log('ESP32 şablonunun 13 modeli açıldı.');
const tone=Float32Array.from({length:rate},(_,i)=>.09*Math.sin(2*Math.PI*160*i/rate+.91));
tone.fill(0,2000,2048);
const gaps=Voice.analyse(tone,rate);
assert.equal(gaps.fixed,1);
assert(gaps.audio.slice(2000,2048).some(v=>Math.abs(v)>.04));
assert(tone.slice(2000,2048).every(v=>v===0));
assert.deepEqual(Voice.analyse(tone,rate,false).audio,tone);
tone.fill(0,2000,4000);
assert.equal(Voice.analyse(tone,rate).fixed,0);
console.log('Kısa kesinti, uzun sessizlik ve ham kayıt koruması geçti.');
