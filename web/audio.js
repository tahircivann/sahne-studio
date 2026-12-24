/* Non-destructive narration chain. Analysis runs in 10 ms windows. */
const Voice=(()=>{
// Repair only short, hard-edged digital dropouts. The source buffer is never modified.
 function repair(x,rate){
  const lo=Math.ceil(rate*.0006),hi=Math.ceil(rate*.004),window=Math.ceil(rate*.0025);
  let fixed=0;
  for(let i=1;i<x.length-1;i++){
   if(Math.abs(x[i])>1/32768)continue;
   const a=i;
   while(i<x.length&&Math.abs(x[i])<=1/32768)i++;
   const n=i-a;
   if(n<lo||n>hi||i>=x.length||Math.min(Math.abs(x[a-1]),Math.abs(x[i]))<.006)continue;
   const first=Math.max(n+1,Math.floor(rate/350)),last=Math.min(a-window,x.length-i-window,Math.ceil(rate/75));
   let lag=0,best=.55;
   // Find a local pitch period on either side. Avoid interpolating noisy consonants.
   for(let k=first;k<=last;k++){
    let dot=0,power=0;
    for(let j=0;j<window;j+=2){
     const u=x[a-1-j],v=x[a-1-j-k],r=x[i+j],s=x[i+j+k];
     dot+=u*v+r*s;power+=u*u+v*v+r*r+s*s
    }
    const match=2*dot/(power+1e-10);
    if(match>best){best=match;lag=k}
   }
   if(!lag)continue;
   for(let j=0;j<n;j++){
    const t=(j+1)/(n+1);
    x[a+j]=(1-t)*x[a+j-lag]+t*x[a+j+lag]
   }
   fixed++
  }
  return fixed
 }
 function analyse(input,rate,enhance=true){
  const n=input.length,step=Math.max(1,Math.round(rate*.01)),x=new Float32Array(n);
  const levels=[],cut=Math.exp(-2*Math.PI*75/rate);
  for(let i=0;i<n;i++)x[i]=Number.isFinite(input[i])?input[i]:0;
  const fixed=enhance?repair(x,rate):0;
  let y=0,last=0;
  for(let i=0;i<n;i++){
   const v=x[i];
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
  let gain=enhance?Math.min(16,.125/Math.max(.0001,Math.sqrt(rms/(count||1)))):1;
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
  return {audio:out,fixed,trim:(n-out.length)/rate,empty:false,gain:20*Math.log10(gain),levels}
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
