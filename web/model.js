/* Sahne • yerel WebGL 2 montaj motoru. Birim +Y yukarı. */
const Model3D=(()=>{
const tau=2*Math.PI,rad=Math.PI/180;
const palette=[[.17,.73,.68],[.24,.42,.78],[.91,.73,.38],[.73,.80,.89],[.86,.4,.19],[.62,.45,.9]];
const steel=[.67,.76,.87],brass=[1,.64,.21];
const defaults=()=>({hareket:'explode',aci:31,egim:24,donus:52,yakin:100,ayrim:100,rehber:true,obj:'',parca:-1,eksen:'all',keys:[],linear:false,section:'',plane:0});
const actions={explode:'Parçaları ayır',assemble:'Birleştir',align:'Plakaları hizala',bolt:'Cıvatayı geçir',washer:'Pulu tak',nut:'Somunu çevir',turn:'Birleşik görünüm',still:'Ayrık görünüm'};
const axes={all:null,auto:[],up:[0,1,0],down:[0,-1,0],left:[-1,0,0],right:[1,0,0],front:[0,0,1],back:[0,0,-1]};
const common=['turn','explode','assemble','still'];
function readProps(s){
 let o=defaults();
 o.keys=Motion.read(s.keys);o.linear=!!s.linear;
 if(['X','Y','Z'].includes(s.section))o.section=s.section;
 if(Number.isFinite(s.plane))o.plane=clip(s.plane,-150,150);
 for(const [k,l,h] of [['aci',-180,180],['egim',-70,80],['donus',-360,360],['yakin',65,155],['ayrim',0,120],['parca',-1,63]])
  if(Number.isFinite(s[k]))o[k]=Math.round(clip(s[k],l,h));
 o.rehber=s.rehber!==false;if(Object.hasOwn(axes,s.eksen))o.eksen=s.eksen;
 if(typeof s.obj==='string'&&s.obj){parseObj(s.obj);o.obj=s.obj}
 if(Object.hasOwn(actions,s.hareket)&&(!o.obj||common.includes(s.hareket)))o.hareket=s.hareket;
 return o
}
let view,gl,program,loc={},built,customCache=null,activeMeshes=null,drawList=[],failed=false;
function start(){
 view=document.createElement('canvas');
 gl=view.getContext('webgl2',{alpha:true,antialias:true,preserveDrawingBuffer:true,premultipliedAlpha:true});
 if(!gl){failed=true;return}
 const vs=`#version 300 es
 layout(location=0) in vec3 point;
 layout(location=1) in vec3 normal;
 uniform vec3 delta;
 uniform vec2 angle;
 uniform float spin;
 uniform float zoom;
 out vec3 N;
 out vec3 P;
 out vec3 local;
 vec3 yaw(vec3 p,float a){return vec3(cos(a)*p.x+sin(a)*p.z,p.y,-sin(a)*p.x+cos(a)*p.z);}
 vec3 camera(vec3 p){
   vec3 q=yaw(p,angle.x);
   float c=cos(angle.y),s=sin(angle.y);
   return vec3(q.x,c*q.y-s*q.z,s*q.y+c*q.z);
 }
 void main(){
   vec3 pos=yaw(point,spin)+delta;
   N=camera(yaw(normal,spin));local=point;P=pos;
   vec3 p=camera(pos);
   gl_Position=vec4(p.xy*zoom,-p.z*.14,1.);
 }`;
 const fs=`#version 300 es
 precision highp float;
 in vec3 N;
 in vec3 P;
 in vec3 local;
 out vec4 finalColor;
 uniform vec3 color;
 uniform float metal;
 uniform float focus;
 uniform float ao;
 uniform vec4 plane;
 void main(){
  if(dot(P,plane.xyz)>plane.w)discard;
  vec3 n=normalize(N);
  if(n.z<0.) n=-n;
  vec3 eye=vec3(0.,0.,1.);
  vec3 light=normalize(vec3(-.72,.92,.6));
  vec3 r=reflect(-eye,n);
  float top=max(0.,dot(n,light));
  float fill=max(0.,dot(n,normalize(vec3(.74,.37,.45))));
  vec3 diffuse=color*(.36+.56*top+.24*fill+.08*n.y);
  float rim=pow(1.-clamp(n.z,0.,1.),3.);
  vec3 env=vec3(.39,.50,.66)*(.65+.4*r.y);
  env+=vec3(.91,.97,1.)*smoothstep(.72,.93,r.y);
  env+=vec3(.76,.88,1.)*pow(max(0.,dot(r,normalize(vec3(-1.,.26,.46)))),6.);
  env+=vec3(1.,.88,.64)*pow(max(0.,dot(r,normalize(vec3(.82,.38,.32)))),12.);
  env+=vec3(.38,.47,.6)*(1.-smoothstep(.03,.25,abs(r.y+.35)));
  vec3 c=mix(diffuse,diffuse*.55+color*env*.77,metal);
  c+=vec3(.67,.83,.94)*(.12+metal*.38)*rim;
  c+=pow(max(0.,dot(light,r)),32.)*(.25+.32*metal);
  float edge=smoothstep(.35,.68,length(P.xz));
  c*=mix(1.,.61+.39*edge,ao);
  c=mix(c,vec3(1.,.63,.18)*(.68+.48*top),focus*.47);
  c+=focus*vec3(.24,.12,.02)*rim;
  finalColor=vec4(c,1.);
 }`;
 function shader(k,s){let a=gl.createShader(k);gl.shaderSource(a,s);gl.compileShader(a);if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));return a}
 program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,vs));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fs));gl.linkProgram(program);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);for(let n of ['angle','zoom','delta','spin','color','metal','focus','ao','plane'])loc[n]=gl.getUniformLocation(program,n);
 gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.clearColor(0,0,0,0);
 view.addEventListener('webglcontextlost',e=>{e.preventDefault();failed=true});
 view.addEventListener('webglcontextrestored',()=>{failed=false;gl=null;activeMeshes=null;drawList=[]});
}
const unit=v=>{let l=Math.hypot(...v)||1;return v.map(n=>n/l)};
function tri(data,a,b,c){
 const u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]);
 const n=unit([u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]);
 for(const p of [a,b,c])data.push(...p,...n)
}
function quad(m,a,b,c,d){tri(m.data,a,b,c);tri(m.data,a,c,d)}
function mesh(name,color,metal=0){return {name,color,metal,data:[]}}
function ring(m,profile,n=96){
 function point(i,r,y,kind='round'){
  let a=i*tau/n;
  if(kind==='hex')r*=Math.cos(Math.PI/6)/Math.cos((a+Math.PI/6)%(Math.PI/3)-Math.PI/6);
  if(kind==='plate'){
   let x=Math.cos(a),z=Math.sin(a);
   r/=Math.pow(Math.pow(x/1.26,12)+Math.pow(z/.93,12),1/12)
  }
  return [r*Math.cos(a),y,r*Math.sin(a)]
 }
 for(let i=0;i<n;i++)for(let j=1;j<profile.length;j++){
  const a=profile[j-1],b=profile[j];
  quad(m,point(i,...a),point(i+1,...a),point(i+1,...b),point(i,...b))
 }
 return m
}
function hardware(){
 let bolt=mesh('Cıvata',steel,1);
 ring(bolt,[[0,-.974],[.42,-.974,'hex'],[.47,-.927,'hex'],[.47,-.675,'hex'],[.415,-.614,'hex'],[.353,-.614],[.353,-.6],[.21,-.6],[.21,.702],[.178,.742],[0,.742]]);
 // Sağ diş. Somun bir turda 0,10 birim ilerler.
 const thread=(a,r,h)=>[r*Math.cos(a),.674-a*.1/tau+h,r*Math.sin(a)];
 for(let i=0;i<12*64;i++){
  const a=i*tau/64,b=(i+1)*tau/64;
  for(let sign of [1,-1])quad(bolt,thread(a,.207,.048*sign),thread(a,.26,.009*sign),thread(b,.26,.009*sign),thread(b,.207,.048*sign));
  quad(bolt,thread(a,.26,.009),thread(a,.26,-.009),thread(b,.26,-.009),thread(b,.26,.009))
 }
 function plate(y,c,title){return ring(mesh(title,c,.1),[[.304,y],[.973,y,'plate'],[1,y+.033,'plate'],[1,y+.277,'plate'],[.973,y+.31,'plate'],[.304,y+.31],[.281,y+.286],[.281,y+.024],[.304,y]])}
 const washer=ring(mesh('Düz pul',brass,.73),[[.283,.02],[.52,.02],[.54,.038],[.54,.103],[.52,.12],[.283,.12],[.27,.105],[.27,.035],[.283,.02]]);
 let nut=ring(mesh('Somun',steel,.94),[[.26,.12],[.407,.12,'hex'],[.468,.177,'hex'],[.468,.472,'hex'],[.407,.526,'hex'],[.26,.526],[.227,.495],[.227,.151],[.26,.12]]);
 // Yön işareti somunla birlikte hareket eder.
 const marker=mesh('Yön işareti',[.98,.49,.11],.15);
 quad(marker,[.28,.527,-.027],[.35,.527,-.027],[.35,.527,.027],[.28,.527,.027]);
 return [bolt,plate(-.6,palette[1],'Alt plaka'),plate(-.29,palette[0],'Üst plaka'),washer,nut,marker]
}
function parseObj(text){
 if(customCache?.text===text)return customCache.parts;
 if(!text||text.length>3000000)throw Error('OBJ en fazla 3 MB olabilir.');
 let material=null,pts=[],list=[],name='Model',obj=null,triangles=0,lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 for(let line of text.split(/\r?\n/)){
  const [cmd,...args]=line.split('#')[0].trim().split(/\s+/);
  if(cmd==='o'||cmd==='g'){name=args.join(' ').slice(0,40)||'Parça';obj=null;material=null}
  else if(cmd==='usemtl'&&/^sahne_[0-9a-f]{6}$/i.test(args[0])){
   material=args[0].slice(6).match(/../g).map(v=>parseInt(v,16)/255)
  }
  else if(cmd==='v'){
   const v=args.slice(0,3).map(Number);
   if(v.length!==3||!v.every(x=>Number.isFinite(x)&&Math.abs(x)<1e10))throw Error('OBJ koordinatları geçersiz.');
   pts.push(v)
  }else if(cmd==='f'&&args.length>=3){
   if(!obj){
    if(list.length>=64)throw Error('En fazla 64 parça kullanılabilir.');
    obj=mesh(name,material||palette[list.length%palette.length],.24);list.push(obj);obj.bounds=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]]
   }
   const poly=args.map(e=>{
    const i=Number(e.split('/')[0]),v=pts[i<0?pts.length+i:i-1];if(!v)throw Error('OBJ yüzey dizini hatalı.');
    for(let k=0;k<3;k++){
     lo[k]=Math.min(lo[k],v[k]);hi[k]=Math.max(hi[k],v[k]);
     obj.bounds[0][k]=Math.min(obj.bounds[0][k],v[k]);obj.bounds[1][k]=Math.max(obj.bounds[1][k],v[k])
    }return v
   });
   for(let j=1;j<poly.length-1;j++){
    if(++triangles>45000)throw Error('Modeli 45.000 üçgenin altına sadeleştir.');
    tri(obj.data,poly[0],poly[j],poly[j+1])
   }
  }
 }
 if(!triangles)throw Error('OBJ dosyasında yüzey bulunamadı.');
 const ctr=lo.map((x,j)=>(x+hi[j])/2),scale=2.7/Math.hypot(...hi.map((x,j)=>x-lo[j]));
 if(!Number.isFinite(scale))throw Error('Model boyutu geçersiz.');
 list.forEach((v,i)=>{
  v.mid=ctr.map((c,k)=>((v.bounds[0][k]+v.bounds[1][k])/2-c)*scale);
  v.dir=Math.hypot(...v.mid)>.05?unit(v.mid):[0,(i+1)/(list.length+1)*2-1,0];
  for(let j=0;j<v.data.length;j+=6)for(let k=0;k<3;k++)v.data[j+k]=(v.data[j+k]-ctr[k])*scale
 });
 customCache={text,parts:list};return list
}
function upload(parts){
 if(activeMeshes===parts)return;
 for(let a of drawList){gl.deleteBuffer(a.buf);gl.deleteVertexArray(a.vao)}
 drawList=parts.map(m=>{
  let vao=gl.createVertexArray(),buf=gl.createBuffer();gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,buf);
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(m.data),gl.STATIC_DRAW);
  for(let j=0;j<2;j++){gl.enableVertexAttribArray(j);gl.vertexAttribPointer(j,3,gl.FLOAT,false,24,j*12)}
  return {vao,buf,n:m.data.length/6}
 });activeMeshes=parts
}
function smooth(x){x=clip(x);return x*x*(3-2*x)}
// Orthographic depth buffer for OBJ previews on devices without WebGL 2.
// Share the camera, normalization and part transforms with the WebGL renderer.
function rasterizer(px,zoom,yaw,pitch){
 const ctx=view.getContext('2d'),image=ctx.createImageData(px,px);
 const depth=new Float32Array(px*px).fill(-Infinity);
 const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
 function project(x,y,z){
  const u=cy*x+sy*z,v=cy*z-sy*x;
  return [u,cp*y-sp*v,sp*y+cp*v]
 }
 function draw(part,delta,focus){
  const p=part.data;
  function point(i){
   const [x,y,z]=project(p[i]+delta[0],p[i+1]+delta[1],p[i+2]+delta[2]);
   return [(1+x*zoom)*px/2-.5,(1-y*zoom)*px/2-.5,z]
  }
  for(let i=0;i<p.length;i+=18){
   const [x,y,z]=point(i),[u,v,w]=point(i+6),[a,b,c]=point(i+12);
   const area=(u-x)*(b-y)-(v-y)*(a-x);
   if(Math.abs(area)<1e-8)continue;
   const [nx,ny,nz]=project(p[i+3],p[i+4],p[i+5]);
   const light=.56+.57*Math.max(0,-.52*nx+.61*ny+.60*nz);
   const shine=42*Math.pow(Math.max(0,-.29*nx+.34*ny+.89*nz),22);
   const rgb=part.color.map((v,k)=>255*v*light+shine+(focus?[30,17,0][k]:0));
   const left=Math.max(0,Math.ceil(Math.min(x,u,a))),right=Math.min(px-1,Math.floor(Math.max(x,u,a)));
   const top=Math.max(0,Math.ceil(Math.min(y,v,b))),bottom=Math.min(px-1,Math.floor(Math.max(y,v,b)));
   for(let j=top;j<=bottom;j++)for(let k=left;k<=right;k++){
    const t=((k-x)*(b-y)-(j-y)*(a-x))/area,r=((u-x)*(j-y)-(v-y)*(k-x))/area;
    if(t< -1e-6||r< -1e-6||t+r>1.000001)continue;
    const d=z+t*(w-z)+r*(c-z),idx=j*px+k;
    if(d<=depth[idx])continue;
    depth[idx]=d;
    for(let n=0;n<3;n++)image.data[idx*4+n]=rgb[n];
    image.data[idx*4+3]=255
   }
  }
 }
 return {draw,finish:()=>ctx.putImageData(image,0,0)}
}
function paint3D(ctx,s,u,x,y,tall,q,accent){
 if(!gl&&!failed)start();
 const cpu=!gl&&!s.section&&s.obj;
 if(!cpu&&(failed||!gl)){ctx.fillStyle='#ffbb80';ctx.font='22px Manrope';ctx.textAlign='center';ctx.fillText('WebGL 2 desteği gerekli',x,y);return}
 const size=tall?498:588,px=Math.round(size*q);
 if(view.width!==px){view.width=px;view.height=px;if(!cpu)gl.viewport(0,0,px,px)}
 if(!cpu)gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 const parts=s.obj?parseObj(s.obj):(built??=hardware());
 if(!cpu)upload(parts);
 const pose=Motion.pose(s,u);
 x+=pose.x;y+=pose.y;
 if(!cpu)gl.uniform4f(loc.plane,+(s.section==='X'),+(s.section==='Y'),+(s.section==='Z'),s.section?s.plane/100:1);
 const m=s.hareket,z=smooth((u-.12)/.74);
 const sep=(m==='turn'?0:m==='explode'?z:m==='assemble'?1-z:1)*s.ayrim/100;
 const yaw=(s.aci+u*s.donus+pose.yaw)*rad,pitch=s.egim*rad;
 let d=[0,0,0,0,0],focus=s.parca,spin=0,hide=[],shift=0;
 const down=1-z;
 if(!s.obj){
  switch(m){
   case 'align':d[2]=.83*down;shift=.44*down;hide=[0,3,4,5];focus=2;break;
   case 'bolt':d[0]=-1.45*down;hide=[3,4,5];focus=0;break;
   case 'washer':d[3]=1.06*down;hide=[4,5];focus=3;break;
   case 'nut':{
    const approach=smooth(u/.27),thread=smooth((u-.27)/.64);
    d[4]=1.24-.64*approach-.60*thread;spin=-tau*6*thread;focus=4;break
   }
   default:d=[-1.42*sep,0,.49*sep,1.10*sep,1.66*sep];spin=sep*4*tau;break
  }
  d[5]=d[4]
 }
 const basis=s.obj?1.54+sep*.82:m==='bolt'?2.17-z*.40:m==='nut'?2.06-z*.32:1.75+Math.max(0,sep* .81)*Number(common.includes(m));
 const zoom=s.yakin*pose.zoom/10000/basis;
 const raster=cpu?rasterizer(px,zoom,yaw,pitch):null;
 if(!cpu){gl.uniform2f(loc.angle,yaw,pitch);gl.uniform1f(loc.zoom,zoom)}
 const origin=m==='bolt'&&!s.obj?.52*down:0;
 let pin;
 parts.forEach((part,i)=>{
  if(hide.includes(i))return;
  const dir=s.obj&&focus>=0&&focus<parts.length&&s.eksen!=='all'?(i===focus?(s.eksen==='auto'?part.dir:axes[s.eksen]):[0,0,0]):part.dir;
  const delta=s.obj?dir.map(v=>v*sep*.77):[i===2?shift:0,d[i]+origin,0];
  if(cpu)raster.draw(part,delta,i===focus);
  else{
   const a=drawList[i];gl.bindVertexArray(a.vao);
   gl.uniform3fv(loc.delta,delta);gl.uniform1f(loc.spin,!s.obj&&i>=4?spin:0);
   gl.uniform3fv(loc.color,part.color);gl.uniform1f(loc.metal,part.metal);gl.uniform1f(loc.focus,i===focus?1:0);
   gl.uniform1f(loc.ao,!s.obj&&[1,2].includes(i)?clip(1-Math.abs(d[3]-d[i])*2):0);
   gl.drawArrays(gl.TRIANGLES,0,a.n);
  }
  if(focus===i){
   const reach=[.25,.64,.65,.406,.33][i]||0;
   const b=s.obj?part.mid:[reach*Math.cos(yaw),[-.785,-.29,.02,.12,.526][i]||0,reach*Math.sin(yaw)];
   const [X,Y,Z]=b.map((v,j)=>v+delta[j]);
   pin=[x+(X*Math.cos(yaw)+Z*Math.sin(yaw))*size*.5*zoom,y-(Y*Math.cos(pitch)-(-X*Math.sin(yaw)+Z*Math.cos(yaw))*Math.sin(pitch))*size*.5*zoom,part.name]
  }
 });
 raster?.finish();
 ctx.save();ctx.translate(x,y);
 ctx.strokeStyle=accent+'28';ctx.lineWidth=1.2;
 for(let j=0;j<4;j++){ctx.rotate(Math.PI/2);ctx.beginPath();ctx.arc(0,0,size*.47,-.57,.57);ctx.stroke()}
 ctx.drawImage(view,-size/2,-size/2,size,size);ctx.restore();
 if(pin&&s.rehber){
  let [px,py,name]=pin;px=clip(px,x-size*.43,x+size*.43);py=clip(py,y-size*.43,y+size*.43);
  const ax=x+size*.47,ay=clip(py-62,y-size*.45,y+size*.42);
  ctx.save();ctx.font='800 18px Manrope,Arial';ctx.textAlign='right';ctx.lineWidth=2;
  const width=Math.min(157,ctx.measureText(name).width+24);
  ctx.strokeStyle='#ffcd75';ctx.fillStyle='#ffcd75';ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(ax-width-7,ay);ctx.lineTo(ax,ay);ctx.stroke();
  ctx.beginPath();ctx.arc(px,py,5,0,tau);ctx.fill();ctx.beginPath();ctx.roundRect(ax-width,ay-18,width,36,8);ctx.fill();
  ctx.fillStyle='#162331';ctx.fillText(name,ax-12,ay+6,width-24);ctx.restore()
 }
}
return {defaults,actions,common,parseObj,readProps,paint:paint3D,available:()=>{if(!gl&&!failed)start();return !failed}}
})();
