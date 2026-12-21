/* Non-destructive narration chain. Analysis runs in 10 ms windows. */
const Voice=(()=>{
 function analyse(input,rate,enhance=true){
  const n=input.length,step=Math.max(1,Math.round(rate*.01)),x=new Float32Array(n);
  const levels=[],cut=Math.exp(-2*Math.PI*75/rate);
  let y=0,last=0;
  for(let i=0;i<n;i++){
   const v=Number.isFinite(input[i])?input[i]:0;
   y=cut*(y+v-last);last=v;x[i]=enhance?y:v
  }
  for(let i=0;i<n;i+=step){
   let sum=0,end=Math.min(n,i+step);
   for(let j=i;j<end;j++)sum+=x[j]*x[j];
   levels.push(Math.sqrt(sum/(end-i)))
  }
  const sorted=[...levels].sort((a,b)=>a-b),hi=sorted[Math.floor(sorted.length*.96)]||0;
  const gate=Math.max(.0012,Math.min(.022,Math.max(hi*.045,Math.min(hi*.18,(sorted[Math.floor(sorted.length*.15)]||0)*2.3))));
  const live=levels.map(v=>v>=gate);
  let a=live.indexOf(true),b=live.lastIndexOf(true);
  if(a<0)return {audio:x,empty:true,trim:0,gain:0,levels};
  let from=enhance?Math.max(0,(a-12)*step):0,to=enhance?Math.min(n,(b+19)*step):n;
  const out=x.slice(from,to);
  let rms=0,count=0;
  for(const v of levels)if(v>gate){rms+=v*v;count++}
  let gain=enhance?Math.min(8,.125/Math.max(.0001,Math.sqrt(rms/(count||1)))):1;
  if(enhance){
   let env=1;
   for(let i=0;i<out.length;i++){
    const k=Math.floor((from+i)/step),target=live[k-1]||live[k]||live[k+1]?1:.16;
    env+=(target-env)/(rate*(target>env?.002:.055));
    let val=out[i]*gain*env;
    if(Math.abs(val)>.36)val=Math.sign(val)*(.36+.51*Math.tanh((Math.abs(val)-.36)/.51));
    out[i]=val*Math.min(1,i/(.005*rate),(out.length-1-i)/(.012*rate))
   }
  }
  return {audio:out,trim:(n-out.length)/rate,empty:false,gain:20*Math.log10(gain),levels}
 }
 function settings(s){
  const finite=(v,d,l,h)=>Number.isFinite(v)?Math.max(l,Math.min(h,v)):d;
  return {enhance:s.enhance!==false,volumeV:finite(s.volumeV,100,0,180),inV:finite(s.inV,0,0,60),outV:finite(s.outV,0,0,60),delay:finite(s.delay,0,0,59),cues:Array.isArray(s.cues)?s.cues.slice(0,200).filter(c=>c&&Number.isFinite(c.start)&&Number.isFinite(c.end)&&typeof c.text==='string').map(c=>({start:c.start,end:c.end,text:c.text.slice(0,500)})):[]}
 }
 const cache=new WeakMap();
 async function prepare(s,raw=false){
  const buf=await decode(s.voice),r=buf.sampleRate;
  let start=raw?0:Math.min(buf.length-1,Math.round(s.inV*r)),end=raw?buf.length:Math.min(buf.length,s.outV?Math.round(s.outV*r):buf.length);
  if(end<=start)throw Error('Ses bitişi başlangıçtan sonra olmalı.');
  let key=[start,end,raw?false:s.enhance].join(':');
  if(cache.get(buf)?.key===key)return cache.get(buf);
  const mono=new Float32Array(end-start);
  for(let k=0;k<buf.numberOfChannels;k++){
   let c=buf.getChannelData(k);
   for(let j=0;j<mono.length;j++)mono[j]+=c[start+j]/buf.numberOfChannels
  }
  const result=analyse(mono,r,!raw&&s.enhance);
  const buffer=audio().createBuffer(1,result.audio.length,r);
  buffer.copyToChannel(result.audio,0);
  const data={...result,buffer,key,original:buf.duration};cache.set(buf,data);return data
 }
 function duck(samples,music,step,rate){
  // Gain follows speech with lookahead. Both arrays are mono.
  let target=new Float32Array(Math.ceil(samples.length/step)),prev=0;
  for(let i=0;i<samples.length;i+=step){
   let power=0;
   for(let j=i;j<Math.min(i+step,samples.length);j++)power+=samples[j]**2;
   let v=Math.min(1,Math.sqrt(power/step)/.027);prev=Math.max(v,prev*.95);target[i/step]=prev
  }
  let env=0;
  for(let i=0;i<music.length;i++){
   const j=Math.floor(i/step),val=Math.max(target[j]||0,target[j+4]||0);
   env+=(val-env)/((val>env?.011:.17)*rate);music[i]*=1-.78*env
  }
 }
 function track(s){
  const sure=Number.isFinite(s.sure)?Math.min(60,Math.max(1,s.sure)):5;
  return {...settings(s),sure,lang:s.lang==='pl'?'pl':'tr',voice:typeof s.voice==='string'&&s.voice.startsWith('data:audio/')?s.voice:'',speech:String(s.speech||'').slice(0,380)}
 }
 return {analyse,settings,prepare,duck,track}
})();
if(typeof module!=='undefined')module.exports=Voice;
