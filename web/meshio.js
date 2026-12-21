/* Static geometry only. Convert to grouped OBJ for the same project and rendering
   path as the original editor. Resolve buffers exclusively from selected files. */
'use strict';
const MeshIO=(()=>{
 const invalid=()=>{throw Error('Geçersiz veya desteklenmeyen model. Blender dönüştürücüsünü deneyebilirsin.')};
 const check=x=>{if(!x)invalid()};
 const index=x=>Number.isSafeInteger(x)&&x>=0;
 function writer(){
  const lines=[];let points=0,faces=0,parts=0;
  return {
   group(name){
    if(++parts>64)throw Error('En fazla 64 parça kullanılabilir.');
    lines.push('o '+String(name||'Parça '+parts).replace(/[\r\n#]/g,' ').slice(0,40));
    return points+1
   },
   vertex(coords){
    check(++points<=135000&&coords.every(v=>Number.isFinite(v)&&Math.abs(v)<1e10));
    lines.push('v '+coords.map(v=>Number(v.toPrecision(8))).join(' '))
   },
   face(a,b,c){
    if(++faces>45000)throw Error('45.000 üçgen sınırı aşıldı.');
    lines.push('f '+a+' '+b+' '+c)
   },
   end(){
    check(faces>0);
    const raw=lines.join('\n');
    if(raw.length>3000000)throw Error('Model 3 MB OBJ sınırını aştı. Önce sadeleştir.');
    return raw
   }
  }
 }
 function stl(buffer){
  const out=writer(),dv=new DataView(buffer);
  const count=buffer.byteLength>=84?dv.getUint32(80,true):0;
  let v=0;
  function vertex(x,y,z){
   out.vertex([x,z,-y]); // Convert typical Z-up STL without rescaling its units.
   if(++v%3===0)out.face(v-2,v-1,v)
  }
  if(count&&84+50*count===buffer.byteLength){
   out.group('STL');
   for(let i=0;i<count;i++)for(let j=0;j<3;j++){
    const n=96+i*50+j*12;
    vertex(dv.getFloat32(n,true),dv.getFloat32(n+4,true),dv.getFloat32(n+8,true))
   }
  }else{
   const str=new TextDecoder().decode(buffer);
   check(/^\s*solid\b/i.test(str));
   for(const line of str.split(/\r?\n/)){
    const [cmd,...args]=line.trim().split(/\s+/);
    if(cmd.toLowerCase()==='solid'){check(v%3===0);out.group(args.join(' '))}
    if(cmd.toLowerCase()==='vertex'){check(args.length===3);vertex(...args.map(Number))}
   }
  }
  check(v%3===0);return out.end()
 }
 function local(node){
  if(node.matrix){
   check(Array.isArray(node.matrix)&&node.matrix.length===16&&node.matrix.every(Number.isFinite));
   return node.matrix
  }
  const [x,y,z,w]=node.rotation||[0,0,0,1],[a,b,c]=node.scale||[1,1,1],[i,j,k]=node.translation||[0,0,0];
  const m=[
   (1-2*(y*y+z*z))*a,2*(x*y+z*w)*a,2*(x*z-y*w)*a,0,
   2*(x*y-z*w)*b,(1-2*(x*x+z*z))*b,2*(y*z+x*w)*b,0,
   2*(x*z+y*w)*c,2*(y*z-x*w)*c,(1-2*(x*x+y*y))*c,0,
   i,j,k,1
  ];
  check(m.every(Number.isFinite));return m
 }
 function multiply(a,b){
  return b.map((_,n)=>{
   const i=n%4,j=n-i;
   return a[i]*b[j]+a[4+i]*b[j+1]+a[8+i]*b[j+2]+a[12+i]*b[j+3]
  })
 }
 function unpack(buf,glb){
  const text=new TextDecoder();
  if(!glb)return [JSON.parse(text.decode(buf))];
  const dv=new DataView(buf),get=n=>dv.getUint32(n,true);
  check(buf.byteLength>=20&&get(0)===0x46546c67&&get(4)===2&&get(8)===buf.byteLength);
  let doc,bin;
  for(let n=12;n<buf.byteLength;){
   const len=get(n),type=get(n+4);n+=8;check(n+len<=buf.byteLength);
   if(type===0x4e4f534a)doc=JSON.parse(text.decode(buf.slice(n,n+len)));
   if(type===0x004e4942)bin=buf.slice(n,n+len);
   n+=len
  }
  return [doc,bin]
 }
 async function gltf(doc,bin,files){
  check(doc?.asset?.version==='2.0'&&Array.isArray(doc.nodes)&&doc.buffers?.length<=32);
  const buffers=[];let bytes=0;
  for(const b of doc.buffers){
   let data;
   if(!b.uri&&buffers.length===0)data=bin;
   else if(/^data:application\/(gltf-buffer|octet-stream);base64,/.test(b.uri))
    data=Uint8Array.from(atob(b.uri.split(',')[1]),c=>c.charCodeAt(0)).buffer;
   else{
    const name=decodeURIComponent(b.uri);
    const match=files.find(f=>f.name===name&&/\.bin$/i.test(f.name));
    if(!match)throw Error('glTF dosyasıyla birlikte yerel .bin dosyasını da seç.');
    data=await match.arrayBuffer()
   }
   check(data&&index(b.byteLength)&&b.byteLength<=data.byteLength);
   bytes+=data.byteLength;check(bytes<=35*1024*1024);buffers.push(data)
  }
  function reader(id,position){
   const acc=doc.accessors[id],view=doc.bufferViews[acc.bufferView];
   check(view&&!acc.sparse&&index(acc.count)&&acc.count<=135000);
   const type=acc.componentType;
   check(position?acc.type==='VEC3'&&type===5126:acc.type==='SCALAR'&&[5121,5123,5125].includes(type));
   const width=position?12:type===5121?1:type===5123?2:4;
   const start=view.byteOffset??0,off=acc.byteOffset??0,stride=view.byteStride??width;
   check([start,off,stride,view.byteLength].every(index)&&stride>=width&&off+(acc.count-1)*stride+width<=view.byteLength);
   const data=new DataView(buffers[view.buffer],start,view.byteLength);
   return {count:acc.count,get(i){
    const j=off+i*stride;
    if(position)return [0,4,8].map(n=>data.getFloat32(j+n,true));
    return width===4?data.getUint32(j,true):width===2?data.getUint16(j,true):data.getUint8(j)
   }}
  }
  const out=writer(),seen=new Set();
  function visit(id,parent,depth){
   check(index(id)&&!seen.has(id)&&depth<100&&seen.size<1024);seen.add(id);
   const node=doc.nodes[id],m=multiply(parent,local(node));
   if(node.mesh!==undefined){
    const mesh=doc.meshes[node.mesh];
    check(node.skin===undefined&&mesh.primitives.length>0);
    const flip=m[0]*(m[5]*m[10]-m[6]*m[9])-m[4]*(m[1]*m[10]-m[2]*m[9])+m[8]*(m[1]*m[6]-m[2]*m[5])<0;
    let base=out.group(node.name||mesh.name);
    for(const primitive of mesh.primitives){
     check((primitive.mode??4)===4&&!primitive.extensions?.KHR_draco_mesh_compression);
     const positions=reader(primitive.attributes.POSITION,true);
     for(let i=0;i<positions.count;i++){
      const [x,y,z]=positions.get(i);
      out.vertex([0,1,2].map(r=>x*m[r]+y*m[r+4]+z*m[r+8]+m[r+12]))
     }
     const idx=primitive.indices===undefined?{get:i=>i,count:positions.count}:reader(primitive.indices,false);
     check(idx.count%3===0);
     for(let i=0;i<idx.count;i+=3){
      const ids=[i,i+1,i+2].map(n=>idx.get(n));
      check(ids.every(n=>n<positions.count));
      if(flip)ids.reverse();
      out.face(...ids.map(n=>n+base))
     }
     base+=positions.count
    }
   }
   for(const child of node.children||[])visit(child,m,depth+1)
  }
  for(const id of doc.scenes[doc.scene??0].nodes)visit(id,local({}),0);
  return out.end()
 }
 async function read(input){
  const files=Array.from(input),models=files.filter(f=>!f.name.toLowerCase().endsWith('.bin'));
  if(models.length!==1)throw Error('Tek model seç. Gerekiyorsa .bin dosyasını da ekle.');
  if(files.reduce((a,f)=>a+f.size,0)>35*1024*1024)throw Error('Model dosyaları en çok 35 MB olabilir.');
  const f=models[0],ext=f.name.split('.').pop().toLowerCase();
  if(ext==='obj'){
   if(f.size>3000000)throw Error('OBJ en fazla 3 MB olabilir.');
   return f.text()
  }
  if(ext==='stl')return stl(await f.arrayBuffer());
  if(ext==='glb'||ext==='gltf'){
   try{
    const [doc,bin]=unpack(await f.arrayBuffer(),ext==='glb');
    return await gltf(doc,bin,files)
   }
   catch(e){if(e instanceof RangeError||e instanceof SyntaxError||e instanceof TypeError)invalid();throw e}
  }
  throw Error('FBX için Blender ile dönüştürme adımlarını aç.')
 }
 return {read}
})();
if(typeof module!=='undefined')module.exports=MeshIO;
