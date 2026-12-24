/* Sahne — zaman, proje ve boyuta göre saf kare üretimi */
const colors={deniz:['#071322','#62e6cd','#d8e6f4'],gunes:['#201512','#ffad68','#ffe4ca'],mor:['#16132e','#bd9cff','#eee4ff']};
const names={physics:'Fizik · Sıçrama',polka:'Lehçe çizgi film',code:'Kodlama',model:'3D montaj',film:'Film sahnesi',globe:'Dünya',ring:'Oran',type:'Başlık',quote:'Alıntı',date:'Tarih',compare:'Karşılaştırma',image:'Fotoğraf'};
const clip=(x,l=0,h=1)=>Math.max(l,Math.min(x,h)),ease=x=>1-Math.pow(1-clip(x),3),PI=Math.PI;
function sheet(w,h=w){let e=document.createElement('canvas');e.width=w;e.height=h;return e}
let seed=1723;function random(){seed=(seed*16807)%2147483647;return seed/2147483647}
const stars=Array.from({length:560},()=>[random(),random(),random(),random()]);
const earthCache=new Map(),texture=sheet(2048,1024),images=new Map();
let textureData;
async function loadEarth(){
 const geo=window.pack?window.pack.land:await (await fetch('land.json')).json(),ctx=texture.getContext('2d',{willReadFrequently:true});
 ctx.fillStyle='#002851';ctx.fillRect(0,0,2048,1024);
 ctx.fillStyle='#43bda9';ctx.strokeStyle='#9df4db';ctx.lineWidth=1.6;
 for(const poly of geo){ctx.beginPath();for(const [lon,lat] of poly)ctx.lineTo((lon+180)*2048/360,(90-lat)*1024/180);ctx.closePath();ctx.fill();ctx.stroke()}
 const land=ctx.getImageData(0,0,2048,1024).data;
 for(let k=0;k<5;k++){
  const n=sheet(48<<k,24<<k),c=n.getContext('2d'),img=c.createImageData(n.width,n.height);
  for(let i=0;i<img.data.length;i+=4){let v=random()*255;img.data.set([v,v,v,255],i)}
  c.putImageData(img,0,0);ctx.globalAlpha=.19;ctx.drawImage(n,0,0,2048,1024)
 }
 textureData=ctx.getImageData(0,0,2048,1024).data;
 for(let i=0;i<land.length;i+=4){
  const u=(i/4%2048),v=(i/4/2048)|0,ter=land[i]>28;
  let noise=textureData[i]-land[i]*.35-81;
  let grid=(u%128===0||v%128===0)?15:0;
  textureData[i]=land[i]+noise*(ter?1.6:.3)+grid;
  textureData[i+1]=land[i+1]+noise*(ter?1.55:.88)+grid;
  textureData[i+2]=land[i+2]+noise*(ter?1.2:1.24)+grid+9;
 }
}
// Küre yüzeyinden enlem ve boylam hesaplanır.
function globe(ctx,x,y,r,t,rot=0){
 let d=r<105?140:r<295?500:r<380?680:954;
 let a=earthCache.get(d);
 if(!a){
  const can=sheet(d),c=can.getContext('2d'),frame=c.createImageData(d,d);
  let co=new Int32Array(d*d).fill(-1),shade=new Float32Array(d*d),az=new Float32Array(d*d);
  const tilt=.38;
  for(let j=0;j<d;j++)for(let i=0;i<d;i++){
   let k=j*d+i,nx=(2*i+1)/d-1,ny=1-(2*j+1)/d,rr=nx*nx+ny*ny;if(rr>=1)continue;
   const nz=Math.sqrt(1-rr),lat=Math.asin(ny*Math.cos(tilt)+nz*Math.sin(tilt)),long=Math.atan2(nx,nz*Math.cos(tilt)-ny*Math.sin(tilt));
   co[k]=(Math.min(1023,Math.floor((.5-lat/PI)*1024))*2048+Math.floor((long/PI*.5+.5)*2048));
   let light=clip(-.63*nx+.61*ny+.41*nz+.11);
   shade[k]=.08+light*1.16;az[k]=(1-nz)**3*(.16+1.05*light);
   frame.data[4*k+3]=255*clip(nz*11)
  }
  a={can,c,frame,co,shade,az};earthCache.set(d,a)
 }
 let {can,c,frame,co,shade,az}=a,out=frame.data,shift=Math.round((23+t*3.35+rot)*2048/360);
 for(let k=0;k<co.length;k++){
  let h=co[k];if(h<0)continue;
  const src=((h&~2047)|((h+shift)&2047))*4,dst=4*k,b=shade[k],v=az[k];
  out[dst]=textureData[src]*b+v*155+2;out[dst+1]=textureData[src+1]*b+v*228+5;out[dst+2]=textureData[src+2]*b+v*249+14;
 }
 c.putImageData(frame,0,0);
 let g=ctx.createRadialGradient(x,y,r*.92,x,y,r*1.23);g.addColorStop(0,'#52d3ff44');g.addColorStop(.3,'#309dde19');g.addColorStop(1,'#166ba000');
 ctx.fillStyle=g;ctx.fillRect(x-r*1.24,y-r*1.24,r*2.48,r*2.48);
 ctx.drawImage(can,x-r,y-r,2*r,2*r)
}
function fmt(n){return Number(n.toFixed(1)).toLocaleString('tr-TR')}
function duration(p){return p.scenes.reduce((a,b)=>a+Number(b.sure),0)}
function offset(p,i){return p.scenes.slice(0,i).reduce((a,b)=>a+Number(b.sure),0)}
function locate(p,t){let i=0;while(i<p.scenes.length-1&&t>=p.scenes[i].sure-.00001)t-=p.scenes[i++].sure;return [i,Math.max(0,t)]}
function paint(canvas,p,time,explicitIndex=-1){
 const g=canvas.getContext('2d',{alpha:false}),tall=canvas.width<canvas.height;
 const W=tall?720:1280,H=tall?1280:720,q=canvas.width/W;
 const [i,t]=explicitIndex>=0?[explicitIndex,time]:locate(p,time),s=p.scenes[i],type=s.tip;
 const [bg,fg,sub]=colors[p.color],u=clip(t/s.sure),mid=tall?350:912,cy=tall?600:346;
 const slide=1-ease(t*2.5);
 g.setTransform(q,0,0,q,0,0);g.fillStyle=bg;g.fillRect(0,0,W,H);
 if(type==='polka'||type==='code'){
  g.save();
  if(type==='polka')Polka.draw(g,s,u,W,H,p);else Lessons.draw(g,s,u,W,H,p);
  g.restore();
  if(p.progress){g.fillStyle=fg;g.fillRect(0,H-6,W*clip((offset(p,i)+t)/duration(p)),6)}
  return
 }
 if(type==='film'){
  // A rendered shot already carries its titles, labels and captions. Draw it full frame.
  const v=s.pic&&images.get(s.pic),pic=v&&(explicitIndex>=0&&v.cover?v.cover:v);
  if(pic?.width){const r=Math.max(W/pic.width,H/pic.height);g.drawImage(pic,(W-pic.width*r)/2,(H-pic.height*r)/2,pic.width*r,pic.height*r)}
  else{g.fillStyle=sub;g.font='600 26px Manrope,Arial,sans-serif';g.textAlign='center';g.fillText('Film klibi bulunamadı',W/2,H/2)}
  if(p.progress){g.fillStyle=fg;g.fillRect(0,H-6,W*clip((offset(p,i)+t)/duration(p)),6)}
  if(p.fade&&i&&t<.22){g.fillStyle=fg;g.fillRect(0,0,W*(1-ease(t/.22)),H)}
  return
 }
 const rect=(x,y,w,h,col,r=0)=>{g.fillStyle=col;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()};
 const arc=(x,y,r,c,width,span=1,start=-PI/2)=>{g.beginPath();g.arc(x,y,r,start,start+span*2*PI);g.strokeStyle=c;g.lineWidth=width;g.stroke()};
 const txt=(v,x,y,sz,col,wt=700,align='left',max=W-80)=>{
  g.fillStyle=col;g.font=wt+' '+sz+'px Manrope,Arial,sans-serif';g.textAlign=align;g.fillText(v,x,y,max)
 };
 function lines(v,x,y,width,siz,limit,color,align='left',weight=800,center=false){
  let rows=[],z=siz;
  for(;z>10;z-=2){
   g.font=weight+' '+z+'px Manrope,Arial,sans-serif';rows=[''];
   for(let word of v.trim().split(/\s+/)){const n=rows.length-1,d=rows[n]?rows[n]+' '+word:word;if(rows[n]&&g.measureText(d).width>width)rows.push(word);else rows[n]=d}
   if(rows.length<=limit)break
  }
  rows.forEach((v,k)=>txt(v,x,y+(k-(center?(rows.length-1)/2:0))*z*1.13,z,color,weight,align,width))
 }
 let glow=g.createRadialGradient(mid,cy,20,mid,cy,670);glow.addColorStop(0,fg+'19');glow.addColorStop(1,bg+'00');
 g.fillStyle=glow;g.fillRect(0,0,W,H);
 for(let [x,y,a,l] of stars){g.globalAlpha=(.1+a*.48)*(.8+.2*Math.sin(l*8+t));g.fillStyle='#c8e5ff';g.fillRect(x*W,y*H,a*1.85+.35,a*1.85+.35)}
 g.globalAlpha=1;
 const art=['physics','model','globe','image','ring','compare','date'].includes(type)||!!s.pic;
 if(type==='physics'){Motion.particles(g,s,t,mid,tall?620:369,fg)}else if(type==='model'){Model3D.paint(g,s,u,mid,tall?620:369,tall,q,fg)}else if(s.pic&&images.has(s.pic)){
  const asset=images.get(s.pic),pic=explicitIndex>=0&&asset.cover?asset.cover:asset,w=tall?590:558,h=tall?467:474,rate=(s.crop?Math.max:Math.min)(w/pic.width,h/pic.height)*(s.crop?1+.055*u:1);
  g.save();g.beginPath();g.roundRect(mid-w/2,cy-h/2,w,h,26);g.clip();g.drawImage(pic,mid-pic.width*rate/2,cy-pic.height*rate/2,pic.width*rate,pic.height*rate);g.restore()
 }else if(type==='globe'){
  const r=tall?261:300;
  arc(mid,cy,r+27,fg+'30',1.2);arc(mid,cy,r+55,fg+'15',1.1);
  let w=2.8+t*.21;rect(mid+Math.cos(w)*(r+27)-5,cy+Math.sin(w)*(r+27)-5,10,10,fg,5);
  globe(g,mid,cy,r*(.98+u*.06),t,i*28)
 }else if(type==='ring'){
  const r=tall?191:198;g.lineCap='round';
  for(let n=0;n<100;n++)arc(mid,cy,r+44,n%10?sub+'52':sub,2,.001,n*PI/50);
  arc(mid,cy,r,'#ffffff14',39);let v=clip(Number(s.deger)||0,0,100)*ease(t*1.05);
  arc(mid,cy,r,fg,39,v/100);
  txt('%'+fmt(v),mid,cy+28,85,'white',800,'center',320);
  txt(s.vurgu||'ORAN',mid,cy+85,19,fg,700,'center',288)
 }else if(type==='compare'){
  const a=clip(Number(s.deger),0,100),b=clip(Number(s.ikinci),0,100);
  [a,b].forEach((v,j)=>{let y=cy-88+179*j;txt('%'+fmt(v),mid-220,y,68,j?fg:'#fff');rect(mid-220,y+34,434,18,'#ffffff20',9);rect(mid-220,y+34,434*ease(t*1.27-j*.26)*v/100,18,j?fg:'#fff',9)})
 }else if(type==='date'){
  rect(mid-230,cy-139,460,278,fg+'1d',22);rect(mid-230,cy-139,460,10,fg,5);
  txt(s.vurgu||'2026',mid,cy+33+slide*18,93,fg,800,'center',399)
 }else if(type==='image'){
  rect(mid-225,cy-168,450,336,'#ffffff0d',19);txt('Görsel seç',mid,cy+12,32,sub,600,'center')
 }
 const x=tall?54:76,y=tall?94:83;
 rect(x,y-20,7,23,fg,2);rect(x+11,y-13,7,16,fg,2);
 txt(p.brand,x+33,y,21,sub,800,'left',tall?310:450);
 txt(('0'+(i+1)).slice(-2)+'   /   '+('0'+p.scenes.length).slice(-2),W-x,y,20,sub,600,'right');
 let ax=art?x:W/2,cent=art?'left':'center';
 let headY=art?(tall?178:202):(tall?379:172);
 txt(s.etiket.toLocaleUpperCase('tr-TR'),ax,headY,19,fg,800,cent,art?508:W-139);
 let size=art?(tall?62:80):(tall?72:94);
 if(!art&&type==='quote')txt('“',W/2,headY-22,82,fg,800,'center');
 lines(s.baslik,ax,(art?(tall?282:384):(tall?568:380))+slide*25,art?(tall?584:522):W-155,size,art?(tall?2:3):3,'#fff',cent,800,true);
 if(!art&&s.vurgu)txt(s.vurgu,W/2,tall?795:539,22,fg,600,'center',W-124);
 if(p.captions&&s.metin)lines(s.metin,ax,(tall?967:(art?574:609))+slide*15,art?(tall?570:542):W-185,tall?34:27,tall?4:(art?3:2),sub,cent,500,true);
 if(s.kaynak)txt(s.kaynak,x,tall?1110:674,17,sub+'bb',500,'left',tall?526:985);
 if(p.progress){let f=explicitIndex>=0?offset(p,i)+t:time;rect(0,H-6,W*clip(f/duration(p)),6,fg)}
 if(p.fade&&i&&t<.22)rect(0,0,W*(1-ease(t/.22)),H,fg);
}
