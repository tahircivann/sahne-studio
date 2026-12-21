'use strict';
// Time in the scene is normalized to [0,1] so edits to narration length
// preserve the camera choreography. No state is carried across frames.
const Motion=(()=>{
 const fields=['x','y','yaw','zoom'];
 function read(keys){
  const valid=new Map();
  if(Array.isArray(keys))for(const k of keys.slice(0,64)){
   if(!k||![k.at,...fields.map(f=>k[f])].every(Number.isFinite))continue;
   const at=clip(k.at);
   valid.set(at,{at,x:clip(k.x,-150,150),y:clip(k.y,-150,150),yaw:clip(k.yaw,-360,360),zoom:clip(k.zoom,50,175)})
  }
  return [...valid.values()].sort((a,b)=>a.at-b.at)
 }
 function pose(s,u){
  const keys=s.keys||[];
  if(!keys.length)return {x:0,y:0,yaw:0,zoom:100};
  let i=keys.findIndex(k=>k.at>=u);
  if(i<0)return keys.at(-1);
  if(!i)return keys[0];
  const a=keys[i-1],b=keys[i],x=clip((u-a.at)/(b.at-a.at)),v=s.linear?x:x*x*(3-2*x);
  return Object.fromEntries(fields.map(f=>[f,a[f]+v*(b[f]-a[f])]))
 }
 function particles(g,s,t,x,y,accent){
  const grav=s.gravity||9.81,elastic=Math.min(.98,s.elastic/100);
  const left=x-232,floor=y+185;
  g.save();g.translate(left,floor);
  g.lineWidth=1;g.strokeStyle=accent+'34';
  for(let n=0;n<6;n++){
   g.beginPath();g.moveTo(0,-n*74);g.lineTo(464,-n*74);g.stroke()
  }
  g.fillStyle=accent;g.fillRect(0,0,464,4);
  for(let i=0;i<s.balls;i++){
   const r=Math.min(34,200/s.balls),start=i*.12;
   let dt=Math.max(0,t-start),height=4.5-2*(i%3)*.65,v=0;
   // Solve successive impacts exactly, stop below a subpixel bounce.
   while(height>.001){
    const flight=Math.sqrt(2*height/grav);
    if(dt<flight){v=height-grav*dt*dt/2;break}
    dt-=flight;
    const velocity=elastic*grav*flight;
    if(dt<velocity/grav){v=velocity*dt-grav*dt*dt/2;break}
    dt-=velocity/grav;height*=elastic*elastic
   }
   const cx=(i+.5)*464/s.balls,cy=-r-v*72;
   const fill=g.createRadialGradient(cx-r*.4,cy-r*.5,0,cx,cy,r);
   fill.addColorStop(0,'#ffffff');fill.addColorStop(.4,i%2?accent:'#ffc36c');fill.addColorStop(1,i%2?'#277d98':'#b65322');
   g.fillStyle=fill;g.beginPath();g.arc(cx,cy,r,0,Math.PI*2);g.fill()
  }
  g.textAlign='center';g.fillStyle=accent;g.font='700 20px Manrope';
  g.fillText('g = '+grav.toLocaleString('tr-TR')+' m/s²    •    e = '+elastic.toLocaleString('tr-TR'),232,42);g.restore()
 }
 return {pose,read,particles}
})();
