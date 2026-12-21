/* Shared YAML compiler for the editor and CLI. Only declarative geometry is accepted. */
'use strict';
const Recipe=(()=>{
 const yaml=typeof module!=='undefined'?require('./jsyaml.js'):jsyaml;
 const shapes=['box','cylinder','cone','sphere'];
 const kinds=['type','globe','quote','date','code','ring','compare','physics','polka','image','model'];
 const defaultColors=['#38b9ac','#4275cc','#f6bd60','#bccbd9','#e76841','#986ee6'];
 function check(test,msg){if(!test)throw Error(msg)}
 function object(x,key){
  check(x&&typeof x==='object'&&!Array.isArray(x),key+' bir alan listesi olmalı.');return x
 }
 function known(x,list,key){
  const valid=list.split(' ');
  for(const k of Object.keys(object(x,key)))check(valid.includes(k),key+'.'+k+' tanınmıyor.')
 }
 function number(n,min,max,key,int=false){
  check(Number.isFinite(n)&&n>=min&&n<=max&&(!int||Number.isInteger(n)),key+' için '+min+'–'+max+' arasında '+(int?'tam ':'')+'sayı gir.');return n
 }
 function text(s,key,length,optional=false){
  check(typeof s==='string'&&(optional||s.trim())&&s.length<=length,key+' için en çok '+length+' karakterlik metin gir.');return s
 }
 function one(v,choices,key){
  check(choices.includes(v),key+' seçenekleri • '+choices.join(', '));return v
 }
 function vector(x,key,min=-10000){
  check(Array.isArray(x)&&x.length===3,key+' için [x, y, z] gir.');
  return x.map(n=>number(n,min,10000,key))
 }
 function hex(c){check(typeof c==='string'&&/^#[a-f0-9]{6}$/i.test(c),'Renk "#rrggbb" biçiminde olmalı.');return c}
 function parse(source){
  check(typeof source==='string'&&source.length<=4500000,'YAML boyutu en fazla 4,5 milyon karakter olabilir.');
  let depth=0,events=0;
  const doc=yaml.load(source,{schema:yaml.JSON_SCHEMA,listener(event,state){
   if(event==='open'){
    depth++;events++;
    check(depth<=30&&events<=80000,'YAML çok karmaşık.')
   }else{
    depth--;check(!state.anchor,'YAML bağlantıları yerine defaults veya models kullan.')
   }
  }});
  const seen=new Set();
  function visit(o){
   if(o===null||typeof o!=='object')return;
   check(!seen.has(o),'Yinelenen YAML bağlantısı kabul edilmez.');seen.add(o);
   for(const k of Object.keys(o)){
    check(!['__proto__','constructor','prototype','<<'].includes(k),'Geçersiz YAML anahtarı.');
    visit(o[k])
   }
  }
  visit(doc);validate(doc);return doc
 }
 function dump(doc){return yaml.dump(doc,{schema:yaml.JSON_SCHEMA,noRefs:true,lineWidth:110,noCompatMode:true,sortKeys:false})}
 function validate(doc){
  known(doc,'version ollama project render defaults script models scenes','YAML');
  check(doc.version===1,'version değeri 1 olmalı.');
  const ai=doc.ollama??{},project=doc.project??{},render=doc.render??{};
  known(ai,'model temperature seed context max_tokens timeout threads','ollama');
  if(ai.model!==undefined)check(typeof ai.model==='string'&&/^[a-zA-Z0-9][\w./-]{0,100}(:[\w.-]{1,60})?$/.test(ai.model)&&!/cloud/i.test(ai.model),'Yerel Ollama modeli seç.');
  for(const [k,l,h] of [['seed',0,2147483647],['temperature',0,2],['context',1024,16384],['max_tokens',64,8192],['timeout',5,900],['threads',1,64]])
   if(ai[k]!==undefined)number(ai[k],l,h,'ollama.'+k,k!=='temperature');
  known(project,'title brand color ratio music custom volume captions fade progress duck','project');
  for(const [k,choices] of [['color',['deniz','gunes','mor']],['ratio',['land','tall']],['music',['none','tema','custom']]])
   if(k in project)one(project[k],choices,'project.'+k);
  if('volume' in project)number(project.volume,0,100,'volume');
  if('title' in project)text(project.title,'title',64);
  if('brand' in project)text(project.brand,'brand',29,true);
  for(const k of ['captions','fade','progress','duck'])if(k in project)check(typeof project[k]==='boolean',k+' true veya false olmalı.');
  if('custom' in project&&project.custom)check(/^data:audio\//.test(project.custom),'custom için gömülü ses gerekli.');
  known(render,'resolution fps','render');
  if('resolution' in render)one(render.resolution,[720,1080,2160],'resolution');
  if('fps' in render)one(render.fps,[30,60],'fps');
  if(doc.script!==undefined){
   const b=doc.script;
   known(b,'topic notes system language count seconds types model overrides','script');
   if(b.types!==undefined){
    check(Array.isArray(b.types)&&b.types.length,'script.types bir liste olmalı.');
    for(const k of b.types)one(k,kinds.slice(0,8),'script.types')
   }
   if('model' in b)check(typeof b.model==='string'&&Object.hasOwn(doc.models||{},b.model),'script.model için models içinden bir ad seç.');
   if('overrides' in b){
    check(Array.isArray(b.overrides)&&b.overrides.length<=24,'script.overrides en fazla 24 öğe olabilir.');
    b.overrides.forEach((v,i)=>object(v,'script.overrides['+i+']'))
   }
   if('count' in b)number(b.count,1,24,'script.count',true);
   if('seconds' in b)number(b.seconds,1,60,'script.seconds');
   for(const [k,l] of [['topic',300],['notes',5000],['system',3000],['language',60]])
    if(k in b)text(b[k],'script.'+k,l,true)
  }
  object(doc.models??{},'models');
  check(Object.keys(doc.models??{}).length<=24,'En çok 24 model kullan.');
  for(const [id,m] of Object.entries(doc.models??{})){
   check(/^[\p{L}\d_-]{1,48}$/u.test(id),'Model adı harf, rakam, tire veya alt çizgi içermeli.');
   known(m,'prompt system shapes max_parts unit scale segments palette parts layout gap round','models.'+id);
   if('shapes' in m){
    check(Array.isArray(m.shapes)&&m.shapes.length,'shapes bir liste olmalı.');
    m.shapes.forEach(v=>one(v,shapes,'shapes'))
   }
   if('palette' in m){
    check(Array.isArray(m.palette)&&m.palette.length,'palette bir liste olmalı.');
    m.palette.forEach(hex)
   }
   if('layout' in m)one(m.layout,['free','stack-x','stack-y','stack-z'],'layout');
   if('round' in m)check(typeof m.round==='boolean','round true veya false olmalı.');
   number(m.gap??0,0,10000,'gap');
   if('unit' in m)one(m.unit,['m','cm','mm','unit'],'unit');
   for(const k of ['prompt','system'])if(k in m)text(m[k],k,3000);
   number(m.max_parts??64,1,64,'max_parts',true);
   number(m.scale??1,.001,1000,'scale');
   number(m.segments??24,6,64,'segments',true)
  }
  if(doc.scenes!==undefined)check(Array.isArray(doc.scenes)&&doc.scenes.length<=80,'scenes en çok 80 satırlı bir sahne listesi olmalı.');
  if(doc.defaults!==undefined)object(doc.defaults,'defaults')
 }
 // The local axes are XYZ, +Y up. Angles are applied about X, Y, then Z.
 function geometry(m){
  const parts=m.parts,segments=m.segments??24,scale=m.scale??1;
  check(Array.isArray(parts)&&parts.length&&parts.length<=(m.max_parts??64),'Önce 3D üret veya geçerli bir parts listesi gir.');
  const colors=m.palette||defaultColors,unit=m.unit||'unit';
  const lines=['# Sahne • +Y • '+unit],bounds=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];
  // Axis-aligned bounds are a warning only. A rotated part or deliberate
  // intersection can share a bounding box without an assembly error.
  const boxes=[],overlaps=[];
  let count=0,faces=0,cursor=0;
  const axis=['stack-x','stack-y','stack-z'].indexOf(m.layout);
  function face(a,b,c){
   check(++faces<=45000,'45.000 üçgen sınırı aşıldı. segments veya parça sayısını azalt.');
   lines.push('f '+a+' '+b+' '+c)
  }
  for(const [i,p] of parts.entries()){
   const key='parts['+i+']';
   known(p,'name shape size at rotation color',key);
   const name=text(p.name,key+'.name',40);check(!/[\r\n#]/.test(name),'Geçersiz parça adı.');
   const shape=one(p.shape,m.shapes||shapes,key+'.shape');
   const [w,h,depth]=vector(p.size,key+'.size',.0001),at=vector(p.at??[0,0,0],key+'.at');
   const d=m.round&&['cylinder','cone'].includes(shape)?w:depth;
   const points=[];
   const [rx,ry,rz]=vector(p.rotation??[0,0,0],key+'.rotation').map(n=>n*Math.PI/180);
   const color=hex(p.color??colors[i%colors.length]);
   lines.push('o '+name,'usemtl sahne_'+color.slice(1));
   const offset=lines.length;
   function vertex(x,y,z){
    [y,z]=[y*Math.cos(rx)-z*Math.sin(rx),y*Math.sin(rx)+z*Math.cos(rx)];
    [x,z]=[x*Math.cos(ry)+z*Math.sin(ry),z*Math.cos(ry)-x*Math.sin(ry)];
    [x,y]=[x*Math.cos(rz)-y*Math.sin(rz),x*Math.sin(rz)+y*Math.cos(rz)];
    points.push([x,y,z]);return ++count
   }
   const quad=(a,b,c,e)=>{face(a,b,c);face(a,c,e)};
   if(shape==='box'){
    const v=[];
    for(const y of [-1,1])for(const [x,z] of [[-1,-1],[1,-1],[1,1],[-1,1]])v.push(vertex(x*w/2,y*h/2,z*d/2));
    quad(v[0],v[1],v[2],v[3]);quad(v[4],v[7],v[6],v[5]);
    for(let n=0;n<4;n++){const j=(n+1)%4;quad(v[n],v[4+n],v[4+j],v[j])}
   }else{
    const ring=(y,r=1)=>Array.from({length:segments},(_,j)=>{
     const a=2*Math.PI*j/segments;return vertex(r*w*Math.cos(a)/2,y,r*d*Math.sin(a)/2)
    });
    const layers=[];
    if(shape==='sphere'){
     const steps=Math.ceil(segments/2);
     for(let k=1;k<steps;k++){
      const a=k*Math.PI/steps;layers.push(ring(-Math.cos(a)*h/2,Math.sin(a)))
     }
    }else{
     layers.push(ring(-h/2));if(shape==='cylinder')layers.push(ring(h/2))
    }
    const bottom=vertex(0,-h/2,0),top=vertex(0,h/2,0);
    for(let j=0;j<segments;j++){
     const n=(j+1)%segments;
     face(bottom,layers[0][j],layers[0][n]);
     face(top,layers.at(-1)[n],layers.at(-1)[j]);
     for(let k=1;k<layers.length;k++)quad(layers[k-1][j],layers[k][j],layers[k][n],layers[k-1][n])
    }
   }
   if(axis>=0){
    const coords=points.map(v=>v[axis]);
    at[axis]=cursor-Math.min(...coords);
    cursor=at[axis]+Math.max(...coords)+(m.gap??0)
   }
   const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
   const vertices=points.map(point=>'v '+point.map((v,j)=>{
    const n=Number(((v+at[j])*scale).toPrecision(8));
    lo[j]=Math.min(lo[j],n);hi[j]=Math.max(hi[j],n);
    bounds[0][j]=Math.min(bounds[0][j],n);bounds[1][j]=Math.max(bounds[1][j],n);
    return n
   }).join(' '));
   check(lo.every((v,j)=>hi[j]>v),key+' çok küçük. Koordinatları veya ölçüleri kontrol et.');
   for(const box of boxes){
    if(lo.every((v,j)=>Math.min(hi[j],box.hi[j])-Math.max(v,box.lo[j])>1e-8*scale))
     overlaps.push(box.name+' / '+name)
   }
   boxes.push({name,lo,hi});
   lines.splice(offset,0,...vertices)
  }
  const obj=lines.join('\n')+'\n';
  check(obj.length<=3000000,'OBJ 3 MB sınırını aştı. segments değerini düşür.');
  return {obj,unit,faces,overlaps,vertices:count,parts:parts.length,size:bounds[1].map((v,i)=>v-bounds[0][i])}
 }
 function compile(doc){
  validate(doc);
  const models=new Map();
  function mesh(id){
   check(typeof id==='string'&&Object.hasOwn(doc.models||{},id),'Model bulunamadı • '+id);
   if(!models.has(id))models.set(id,geometry(doc.models[id]));
   return models.get(id)
  }
  for(const [id,m] of Object.entries(doc.models||{}))if(m.parts!==undefined)mesh(id);
  const list=doc.scenes?.length?doc.scenes:Object.keys(doc.models||{}).map(model=>({model,baslik:model}));
  check(list.length,'Sahne yok. Önce senaryo üret veya scenes ekle.');
  let duration=0,mediaSize=0;
  const scenes=list.map((row,i)=>{
   const key='scenes['+i+']',s={sure:6,tip:'type',...doc.defaults,...object(row,key)};
   known(s,'sure tip baslik metin etiket kaynak speech vurgu lang code result deger ikinci pic crop voice cues inV outV delay volumeV enhance other stock reference comparison gravity elastic balls model obj hareket aci egim donus yakin ayrim rehber parca eksen keys linear section plane',key);
   if(s.model!==undefined){
    s.obj=mesh(s.model).obj;s.tip='model';s.baslik??=s.model;delete s.model
   }
   text(s.baslik,key+'.baslik',78);
   one(s.tip,kinds,key+'.tip');
   for(const [k,limit] of Object.entries({metin:176,etiket:44,kaynak:85,speech:380,vurgu:32,code:850,result:82}))
    if(k in s)text(s[k],key+'.'+k,limit,true);
   if('obj' in s){
    text(s.obj,key+'.obj',3000000,true);
    mediaSize+=s.obj.length;
    check(mediaSize<=50000000,'Gömülü modeller toplam 50 MB sınırını aştı. segments veya sahne sayısını azalt.')
   }
   if('eksen' in s)one(s.eksen,['all','auto','up','down','left','right','front','back'],key+'.eksen');
   if('section' in s)one(s.section,['','X','Y','Z'],key+'.section');
   if('keys' in s){
    check(Array.isArray(s.keys)&&s.keys.length<=64,key+'.keys en çok 64 anahtar kare içerebilir.');
    for(const frame of s.keys){
     known(frame,'at x y yaw zoom',key+'.keys');
     for(const [k,l,h] of [['at',0,1],['x',-150,150],['y',-150,150],['yaw',-360,360],['zoom',50,175]])
      number(frame[k],l,h,key+'.keys.'+k)
    }
   }
   if('lang' in s)one(s.lang,['tr','pl'],key+'.lang');
   if('hareket' in s)one(s.hareket,s.obj?['turn','still','explode','assemble']:['turn','still','explode','assemble','align','bolt','washer','nut'],key+'.hareket');
   for(const [k,a,b] of [['aci',-180,180],['egim',-70,80],['donus',-360,360],['yakin',65,155],['ayrim',0,120],['plane',-150,150],['volumeV',0,180],['deger',0,100],['ikinci',0,100],['delay',0,59],['inV',0,60],['outV',0,60],['gravity',.1,30],['elastic',0,98],['balls',1,18]])
    if(k in s)number(s[k],a,b,key+'.'+k);
   if('parca' in s)number(s.parca,-1,63,key+'.parca',true);
   for(const k of ['crop','linear','enhance','rehber'])if(k in s)check(typeof s[k]==='boolean',key+'.'+k+' true veya false olmalı.');
   duration+=number(s.sure,1,60,key+'.sure');return s
  });
  check(duration<=600,'Proje 10 dakikayı aşıyor.');
  return {project:{version:2,...doc.project,render:{resolution:1080,fps:30,...doc.render},scenes},models,duration}
 }
 function request(doc,task,id){
  validate(doc);
  const brief=task==='script'?doc.script:doc.models?.[id];
  check(brief,task==='script'?'script alanını ekle.':'models içinden bir kayıt seç.');
  const {parts,palette,scale,unit,segments,layout,gap,round,overrides,model,...input}=brief;
  return {task,ollama:doc.ollama||{},brief:input}
 }
 function merge(doc,task,id,result){
  const next=JSON.parse(JSON.stringify(doc));
  if(task==='model'){
   next.models[id].parts=result.parts;
   geometry(next.models[id]);
   if(next.scenes?.length&&!next.scenes.some(s=>s.model===id)){
    next.scenes.push({model:id,baslik:id})
   }
  }else{
   next.project={...next.project,title:result.title};
   const base=next.script.model?{model:next.script.model}:{};
   next.scenes=result.scenes.map((s,i)=>({...s,...base,...next.script.overrides?.[i]}))
  }
  return next
 }
 return {parse,dump,compile,geometry,request,merge}
})();
if(typeof module!=='undefined')module.exports=Recipe;
