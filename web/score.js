// One stereo loop for every cut. A short look-ahead lets the music drop before
// speech. Keep it low across short gaps so consecutive lines don't pump.
const Score=(()=>{
  function settings(value={},cut=0){
    const number=(v,fallback,max)=>Number.isFinite(v)?Math.max(0,Math.min(max,v)):fallback
    return {
      enabled:value?.enabled!==false,
      volume:number(value?.volume,50,100),
      duck:number(value?.duck_db,10,24),
      fadeIn:number(value?.fade_in,.65,10),
      fadeOut:number(value?.fade_out,1.8,10),
      offset:number(value?.offsets?.[cut],0,79.99)
    }
  }
  function envelope(seq,music,start=0){
    const duration=seq.duration-start, steps=Math.max(1,Math.ceil(duration*100))
    const curve=new Float32Array(steps+1).fill(1),dt=duration/steps
    const floor=10**(-music.duck/20)
    for(const q of seq.list){
      if(!q.take)continue
      const from=q.start+seq.doc.lead-start,to=from+q.take.duration
      const first=Math.max(0,Math.floor((from-.28)/dt))
      const last=Math.min(steps,Math.ceil((to+1.05)/dt))
      for(let k=first;k<=last;k++){
        const t=k*dt, ramp=Math.max(0,(from-t)/.28,(t-to-.45)/.6)
        curve[k]=Math.min(curve[k],floor+(1-floor)*ramp)
      }
    }
    for(let k=0;k<=steps;k++){
      const t=start+dt*k
      curve[k]*=Math.max(0,Math.min(1,music.fadeIn?t/music.fadeIn:1,
        music.fadeOut?(seq.duration-t)/music.fadeOut:1))
    }
    return curve
  }
  // Float32 interleaved stereo for WebCodecs. Work in blocks to avoid holding
  // a second full-length copy of the mix during video export.
  function mixer(seq,music,buffer,voice){
    const rate=buffer.sampleRate,offset=Math.round(music.offset*rate)
    const curve=envelope(seq,music),scale=(curve.length-1)/(rate*seq.duration)
    const L=buffer.getChannelData(0),R=buffer.getChannelData(buffer.numberOfChannels-1)
    const clip=x=>Math.max(-.99,Math.min(.99,x))
    return (at,n)=>{
      const out=new Float32Array(n*2)
      for(let j=0;j<n;j++){
        const i=at+j,idx=(i+offset)%L.length,v=voice?.[i]||0
        const x=i*scale,k=Math.floor(x)
        const gain=(curve[k]+(curve[k+1]-curve[k])*(x-k))*music.volume/100
        out[2*j]=clip(v+L[idx]*gain)
        out[2*j+1]=clip(v+R[idx]*gain)
      }
      return out
    }
  }
  return {settings,envelope,mixer}
})()
if(typeof module!=='undefined')module.exports=Score
