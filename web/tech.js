// Same timeline and renderer in the offline editor and the batch renderer.
const Tech = (() => {
  const clamp = n => Math.max(0, Math.min(1,n)), pad = n => String(n).padStart(2,'0')
  function plan(doc, cut=0, takes={}) {
    const byId = new Map()
    doc.scenes.forEach((s,i) => {
      const entries=Object.entries(s.lines), weight=([,v])=>v.length+20
      const total=entries.reduce((a,e)=>a+weight(e),0)
      entries.forEach(([id,text],j)=>{
        if (!/^[a-z][a-z0-9_-]*$/i.test(id) || byId.has(id) || typeof text!=='string' || !text.trim()
          || typeof s.duration!=='number' || !(s.duration>0 && s.duration<=300) || !Object.hasOwn(art,s.art) || typeof s.title!=='string')
          throw Error('Sahne veya cümle geçersiz: '+id)
        const take=takes[id]?.text===text ? takes[id] : null
        const len=take ? take.duration+doc.lead+doc.tail : s.duration*weight([id,text])/total
        byId.set(id,{s,i,j,id,text,len,take,count:entries.length})
      })
    })
    if (!byId.size || ![doc.lead,doc.tail].every(v=>Number.isFinite(v)&&v>=0&&v<=5)) throw Error('Süreleri ve sahneleri kontrol edin.')
    let time=0
    const list=(cut ? doc.shorts[cut-1].cues : [...byId.keys()]).map(id=>{
      const v=byId.get(id)
      if(!v) throw Error('Bilinmeyen cümle: '+id)
      const start=time
      time+=v.len
      return {...v,start,end:time}
    })
    if(!list.length) throw Error('Kurgu boş.')
    return {doc,cut,list,duration:time,at:t=>list.find(v=>v.end>t)||list.at(-1)}
  }

  const white='#f3f8ff',cyan='#51f5d4',ice='#67baff',amber='#ffbd71',red='#ff716e',
        dim='#a2bad1',line='#34536f',dark='#071221',blue='#78a0ff',tau=2*Math.PI
  let c,t,j,u,p
  const {sin,cos}=Math
  function box(x,y,w,h,r,fill,edge,width=2) {
    c.beginPath()
    if(r)c.roundRect(x,y,w,h,r)
    else c.rect(x,y,w,h)
    paint(fill,edge,width)
  }
  function paint(fill,edge,width=2) {
    if(fill){c.fillStyle=fill;c.fill()}
    if(edge){c.lineWidth=width;c.strokeStyle=edge;c.stroke()}
  }
  function path(pts,edge,width=2,fill) {
    c.beginPath();c.moveTo(...pts[0])
    for(let i=1;i<pts.length;i++)c.lineTo(...pts[i])
    if(fill)c.closePath()
    paint(fill,edge,width)
  }
  function dot(x,y,r,fill,stroke,width=2) {
    c.beginPath();c.arc(x,y,r,0,tau);paint(fill,stroke,width)
  }
  function light(x,y,r,col) {
    let g=c.createRadialGradient(x,y,0,x,y,r)
    g.addColorStop(0,col);g.addColorStop(1,col.slice(0,7)+'00')
    box(x-r,y-r,2*r,2*r,0,g)
  }
  function font(n,w){c.font=w+' '+n+'px Manrope'+(typeof document==='object'?'':w)+', sans-serif'}
  function txt(s,x,y,n=32,col=white,align='center',max=1090,w=700){
    font(n,w);c.fillStyle=col;c.textAlign=align;c.textBaseline='middle'
    c.fillText(String(s),x,y,max)
  }
  const left=(s,x,y,n,col,max,w)=>txt(s,x,y,n,col,'left',max,w)
  function label(s,x,y,col=cyan,width=205,size=25){
    box(x-width/2,y-29,width,58,14,dark,col+'aa')
    txt(s,x,y,size,col,'center',width-18)
  }
  function packet(pts,col=cyan,speed=0.36,shift=0){
    path(pts,col+'65',3)
    const n=pts.length-1
    for(let q=6;q>=0;q--){
      let v=((t*speed+shift-q*.009+10)%1)*n,k=Math.floor(v)
      const [x,y]=pts[k].map((a,i)=>a+(pts[k+1][i]-a)*(v-k))
      dot(x,y,7-q*.75,col)
    }
  }
  function panel(x,y,w,h){box(x,y,w,h,28,'#0c1c30',line,2.4)}
  function toolbar(x,y,title){
    ;[red,amber,cyan].forEach((a,i)=>dot(x+38*i,y,9,a))
    left(title,x+123,y,25,dim)
  }
  function cursor(x,y,col=white){
    path([[x,y],[x+5,y+46],[x+17,y+35],[x+30,y+56],[x+40,y+50],[x+27,y+30],[x+44,y+27]],dark,3,col)
  }

  // Orthographic box projection. Model coordinates x, depth, height.
  let ang=.64,tilt=.52
  function project(x,d,z){
    return [x*cos(ang)-d*sin(ang), (x*sin(ang)+d*cos(ang))*tilt-z*Math.sqrt(1-tilt*tilt)]
  }
  const navy=['#142942','#234669','#28557b','#5893c6'], mint=['#096865','#0e8986','#1cbca5',cyan]
  function block(x,d,z,w,b,h,colors=navy){
    const pts=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,k])=>project(x+i*w/2,d+k*b/2,z))
    const top=pts.map(([a,y])=>[a,y-h*Math.sqrt(1-tilt*tilt)])
    for(const i of [1,2])path([pts[i],pts[i+1],top[i+1],top[i]],colors[3],1.7,colors[i-1])
    path(top,colors[3],2,colors[2])
  }
  function orbit(end=false) {
    let r=254+9*sin(t*1.35)
    light(0,0,410,'#148bc945')
    for(let k=0;k<7;k++){
      c.beginPath();c.ellipse(0,0,415-k*18,133+k*20,k*.48+t*.055,0,tau);paint(null,k%2?ice+'58':cyan+'4a',2)
      const theta=t*(.27+k*.04)+k*5, a=k*.48+t*.055
      const x=cos(theta)*(415-k*18),y=sin(theta)*(133+k*20)
      dot(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),8,k%2?white:cyan)
    }
    const g=c.createRadialGradient(-82,-133,5,0,0,r)
    ;[[0,'#1c6292'],[.7,'#0b2444'],[.91,'#074062'],[1,'#23b4bb']].forEach(([v,s])=>g.addColorStop(v,s))
    dot(0,0,r,g,cyan,3)
    for(let i=-12;i<=12;i++){
      const l=i*.117
      for(let k=0;k<52;k++){
        let a=t*.35+tau*k/52
        if(cos(a)<0)continue
        dot(r*cos(l)*sin(a),r*sin(l),1.75,cyan+'74')
      }
    }
    txt(end?'5':'?',0,-10,298,white,'center',360,800)
    label(end?'YIL SONRA':'PYTHON',-327,-194,white,183)
    label(end?'KOD':'JAVASCRIPT',313,185,cyan,220)
    label(end?'DOĞAL DİL':'01 10 01',-294,253,amber,188)
  }
  function morph(){
    for(let i=-6;i<=6;i++){
      const pts=[]
      for(let k=0;k<=60;k++){
        const a=k/60
        pts.push([-475+950*a, i*39*cos(a*3.1)+sin(a*9+t*2+i*.45)*75*sin(a*Math.PI)])
      }
      packet(pts,i%2?ice:cyan,.25,.13*(i+6))
    }
    dot(0,0,105,dark,white,3);txt('AI',0,0,84)
    ;['if','return','const','for','else'].forEach((s,i)=>label(s,-423,i*99-198,ice,140,30))
    ;['Fikir','Tasarım','Test'].forEach((s,i)=>label(s,396,i*175-175,cyan,186,32))
  }
  function chip(){
    ang=.68+.24*sin(t*.4);tilt=.55+.08*cos(t*.62)
    c.save();c.translate(0,73)
    for(let i=-5;i<=5;i++)for(let d of [-1,1]){
      const x=i*33
      packet([project(x,210*d,0),project(x,275*d,0),project(x*1.7,340*d,0),project(x*1.7,465*d,0)],ice,.45,(i+5)/10)
      packet([project(210*d,x,0),project(270*d,x,0),project(340*d,x*1.65,0),project(475*d,x*1.65,0)],cyan,.53,(i+5)/10)
    }
    block(0,0,-25,478,478,38)
    for(let i=-6;i<=6;i++){
      block(i*28,199,15,12,76,15,mint);block(199,i*28,15,76,12,15,mint)
    }
    block(0,0,23,350,350,58)
    block(0,0,81,285,285,11,mint)
    block(0,0,92,266,266,10)
    const ax=project(1,0,0),ay=project(0,1,0)
    c.transform(...ax,...ay,...project(0,0,104))
    txt('CPU',0,0,85);c.restore()
    ;['MOV  AX, 5','MOV  BX, 3','ADD  AX, BX'].forEach((s,i)=>label(s,-326+i*304,-288,i<=Math.floor(p*3)?cyan:dim,266,31))
    label(j>=3?'AX  =  8':'ASSEMBLY',359,275,amber,225,32)
  }
  function layers(){
    ang=.61+.23*sin(t*.36);tilt=.39
    for(let i=0;i<4;i++){
      const y=224-(144+sin(t*1.2)*12)*i,col=[ice,blue,cyan,amber][i]
      c.save();c.translate(-119,y)
      block(0,0,-20,460,332,38,i===3?mint:navy)
      const ax=project(1,0,0),ay=project(0,1,0)
      c.save();c.transform(...ax,...ay,...project(0,0,23))
      for(let k=0;k<6;k++)box(-179,-120+40*k,175+160*(.5+.5*cos(k*8+t)),12,3,i===3?dark:col)
      c.restore()
      path([[165,20],[266,20],[305,-15]],col,3);dot(165,20,6,col)
      label(['Donanım','Makine kodu','Dil araçları','Kaynak kod'][i],435,-15,col,223,28)
      c.restore()
    }
  }
  function speech(){
    panel(-510,-306,1020,216)
    left('GÖREV',-457,-252,25,cyan)
    let s='Aynı koltuğun iki kez satılmasını önle.'
    left(s.slice(0,Math.floor(clamp(p*3)*s.length))+(sin(t*5)>0?'|':''),-457,-166,46,white,916)
    for(let i=-33;i<=33;i++){
      const a=12+98*(.5+.5*cos(i*.26+t*3))*(.5+.5*sin(i*3+t*4))
      box(i*14-4,38-a/2,8,a,4,cyan)
    }
    panel(-410,155,820,170)
    left('ÖNERİLEN DEĞİŞİKLİK',-372,207,24,ice)
    left('+   Koltuğu ayır, ardından ödeme al.',-372,265,36,white,750)
  }
  function editor(){
    const idx=j<=4?0:j===5?1:2
    panel(-545,-330,1090,664);toolbar(-499,-274,'VS Code    /    Agents')
    txt('TEMSİLİ',437,-274,22,dim)
    const tabs=[[-536,277,'Sessions'],[-249,437,'Agent'],[198,338,'Changes']]
    for(const [k,[x,w,s]] of tabs.entries()){
      box(x,-226,w,548,12,k===idx?'#153449':dark,k===idx?cyan:line,k===idx?3:1)
      left(s,x+20,-174,31,k===idx?cyan:dim)
    }
    left('Bilet',-510,-83,30)
    ;['Rezervasyon','Testler','Belgeler'].forEach((s,i)=>{
      if(!i)box(-524,-40,250,59,9,'#28516c')
      dot(-493,-10+i*76,6,i?dim:cyan)
      left(s,-470,-10+i*76,26,i?dim:white,193)
    })
    left('Çift satışı araştır.',-213,-77,32)
    left('2 dosya incelendi',-213,4,26,dim)
    left('Çakışma bulundu.',-213,58,31,amber)
    box(-222,178,385,110,15,'#152c44',line)
    left('Görev yaz…',-201,232,26,dim);dot(115,233,27,cyan);txt('↑',115,232,32,dark)
    left('koltuk.ts',221,-79,30)
    ;['−  sat()','+  ayır()','+  ödemeAl()'].forEach((s,i)=>{
      box(213,-21+i*61,309,54,4,i?'#0c4545':'#492838')
      left(s,226,6+i*61,30,i?cyan:red)
    })
    cursor([-363,36,423][idx]+12*sin(t),[6,216,135][idx]+9*cos(t))
  }
  function parallel(){
    for(let i=0;i<3;i++){
      const y=(i-1)*222,col=[cyan,ice,amber][i]
      packet([[-335,0],[-222,0],[-139,y],[-50,y]],col,.51,i*.17)
      panel(-53,y-84,551,168)
      dot(23,y,45,col);txt(i+1,23,y,42,dark)
      left(['Hatayı araştır','Testleri hazırla','Belgeyi güncelle'][i],98,y-24,36,white,375)
      box(98,y+29,341,9,4,line)
      box(98,y+29,341*clamp((p-.09*i)*1.45+.03),9,4,col)
    }
    dot(-354,0,118,dark,cyan,3)
    dot(-354,-29,33,white)
    box(-413,17,118,55,26,white)
    txt('Sen',-354,179,34,white)
  }
  function tests(){
    let ok=j>=4||j===3&&u>.65
    const col=ok?cyan:red
    panel(-488,-309,976,622)
    toolbar(-435,-250,'Terminal    /    bilet')
    left('›   test  rezervasyon',-426,-143,46)
    left('Koltuk A7    ·    2 eşzamanlı istek',-426,-57,35,dim)
    box(-438,18,876,126,17,ok?'#0b3e40':'#482937',col)
    left(ok?'GEÇTİ':'HATA',-394,81,43,col)
    left(ok?'1 bilet satıldı':'2 bilet satıldı',-120,81,44,white,524)
    const step=j<2?j:j===2?2:ok?4:3
    ;['İncele','Planla','Çalıştır','Düzelt','Doğrula'].forEach((s,i)=>{
      dot(-398+i*169,235,8,i<=step?cyan:line)
      left(s,-381+i*169,235,24,i<=step?white:dim)
    })
  }
function seats(){
    c.beginPath();c.moveTo(-380,-263);c.quadraticCurveTo(0,-377,380,-263);paint(null,cyan,8)
    txt('SAHNE',0,-269,25,dim)
    for(let i=0;i<4;i++) for(let k=-5;k<=5;k++){
      const x=k*(71+i*7),y=-171+i*83-k*k*1.65,on=i===2&&k===0
      if(on)light(x,y,107+13*sin(4*t),'#ffbc5985')
      c.save();c.translate(x,y);c.rotate(-k*.044)
      box(-31,-28,62,54,13,on?amber:'#1b3853',on?white:'#45718e')
      box(-34,10,68,22,8,on?'#ff8b38':'#417196',dark)
      if(on)txt('A7',0,-7,26,dark)
      c.restore()
    }
    for(const a of [-1,1]){
      const x=a*304,y=253
      packet([[x-a*122,y],[a*104,y],[0,y-54],[0,38]],a<0?cyan:ice,.44)
      panel(x-127,y-81,254,162)
      txt(a<0?'Alıcı 1':'Alıcı 2',x,y-38,29)
      box(x-97,y,194,53,13,a<0?cyan:ice);txt('Satın al',x,y+26,26,dark)
      cursor(x+46+4*sin(t*4),y+34+13*cos(t*4))
    }
  }
  function transaction(){
    const sold=j>=2
    for(const a of [-1,1]){
      const x=a*383,col=a<0?cyan:sold?red:ice
      packet([[x,-103],[x,-12],[a*174,-12]],col,.65)
      label(a<0?'Alıcı 1':'Alıcı 2',x,-161,col,216,34)
      label(!sold?'İstek':a<0?'Ödemeye geç':'Dolu',x,118,col,260,32)
    }
    for(let i=1;i>=-1;i--){
      const y=i*73
      box(-151,y-39,302,78,0,'#1b4964')
      c.beginPath();c.ellipse(0,y+39,151,51,0,0,tau);paint('#1b4964',ice,3)
      c.beginPath();c.ellipse(0,y-39,151,51,0,0,tau);paint('#256489',ice,3)
      dot(110,y+38,7,cyan)
    }
    box(-93,-70,186,133,19,dark,white,3)
    txt('A7',0,-5,64,white)
    label(sold?'AYRILDI':'MÜSAİT',0,-245,sold?amber:cyan,245,30)
    txt('Koşullu güncelleme',0,283,41)
  }
  function servers(){
    ang=.52+sin(t*.49)*.13;tilt=.46
    const down=j>0 || u>.53
    for(const a of [-1,1]){
      const x=a*318,fault=a<0&&down,col=fault?red:cyan
      const pts=[[0,-261],[0,-174],[x,-174],[x,-76]]
      if(fault)path(pts,red+'80',4)
      else packet(pts,col,.73)
      c.save();c.translate(x,119)
      for(let i=0;i<4;i++){
        const z=71*i
        block(0,0,z,277,191,57,navy)
        for(let l=0;l<9;l++){
          const [px,py]=project(-108+25*l,97,z+26)
          dot(px,py,6,l===0||!fault&&sin(t*5+l*i)>-.4?col:line)
        }
      }
      c.restore()
      label(fault?'Kesinti':a>0&&down?'Devraldı':'Çevrimiçi',x,300,col,239,30)
    }
    label('Yük dengeleyici',0,-274,white,359,32)
  }
  function need(){
    box(-257,-350,514,699,53,'#223a53',line,4)
    box(-240,-332,480,663,40,dark)
    box(-52,-310,104,11,6,line)
    txt('Koltuk A7',0,-228,39)
    dot(0,-18,149,null,line,11)
    const secs=300-Math.floor(p*17)
    c.beginPath();c.arc(0,-18,149,-1.57,tau*secs/300-1.57);paint(null,amber,11)
    txt(pad(Math.floor(secs/60))+':'+pad(secs%60),0,-20,72)
    txt('Kalan süre',0,183,31,dim)
    box(-169,233,338,70,20,cyan);txt('Ödemeye geç',0,268,31,dark)
    c.save();c.translate(0,7*sin(t*2))
    label('Ne kadar vaktim var?',307,-197,amber,410,31)
    label('Koltuk ayrıldı',-322,121,cyan,322,31)
    c.restore()
  }
  function skills(){
    let lastX
    const a=['Kod ve hata ayıklama','Problem çözme','Sistem mimarisi','Veri tabanları','Güvenlik','Yapay zekâ araçları','Ürün geliştirme']
    a.forEach((s,i)=>{
      const y=-291+97*i,active=i===(j===0?0:j===1?0:j===2?Math.min(4,1+Math.floor(u*4)):j===3?5:6)
      const x=-362+52*cos(i*1.22+t*.6)
      if(i)path([[lastX,y-61],[x,y-36]],line,5)
      lastX=x
      dot(x,y,36,active?cyan:dark,active?cyan:ice,3)
      txt(i+1,x,y,32,active?dark:white)
      left(s,-218,y,active?49:42,active?cyan:white,700)
    })
  }
  const art={orbit:()=>orbit(),morph,chip,layers,speech,editor,parallel,tests,seats,transaction,servers,need,skills,closing:()=>orbit(true)}
  function backdrop(W,H,v){
    const x=v?505:1280,y=v?851:480
    const g=c.createRadialGradient(x,y,45,x,y,v?1010:1230)
    g.addColorStop(0,'#123450');g.addColorStop(.52,'#0a1c33');g.addColorStop(1,'#060e1d')
    box(0,0,W,H,0,g)
    c.save()
    c.beginPath()
    for(let a=-19;a<=19;a++){
      c.moveTo(x+a*72,0);c.lineTo(x+a*72,H)
      c.moveTo(0,y+a*72);c.lineTo(W,y+a*72)
    }
    paint(null,'#acdfff0d',1.25)
    for(let k=0;k<256;k++){
      c.fillStyle=k%3?'#a1e2ff40':'#78ffe751'
      const l=k%4+1
      c.fillRect((k*5749.821)%W,(k*k*181.974)%H,l*.68,l*.68)
    }
    c.restore()
  }
  let bg
  function caption(s,x,y,max,size){
    let lines=[],row=''
    font(size,600)
    const width=c.measureText(s).width
    const limit=width>max ? Math.min(max,width/Math.ceil(width/max)+size*2.7) : max
    for(const word of s.split(' ')){
      if(row&&c.measureText(row+' '+word).width>limit){lines.push(row);row=''}
      row+=(row?' ':'')+word
    }
    lines.push(row)
    if(lines.length>(max>900?2:5)&&size>32)return caption(s,x,y,max,size-2)
    for(let k=0;k<lines.length;k++)
      txt(lines[k],x,y+(k-(lines.length-1)/2)*size*1.38,size,white,'center',max,600)
  }
  function draw(canvas,seq,time,sub=true,cover=false){
    const v=seq.cut>0,W=v?1080:1920,H=v?1920:1080
    const q=seq.at(time),{s,i}=q
    j=q.j;u=clamp((time-q.start)/q.len);p=(j+u)/q.count;t=p*s.duration
    c=canvas.getContext('2d')
    c.save();c.scale(canvas.width/W,canvas.height/H);c.lineJoin='round';c.lineCap='round'
    if(!bg||bg.width!==canvas.width||bg.height!==canvas.height){
      bg=typeof document==='object'?document.createElement('canvas'):new canvas.constructor(canvas.width,canvas.height)
      bg.width=canvas.width;bg.height=canvas.height
      const out=c;c=bg.getContext('2d');c.save();c.scale(bg.width/W,bg.height/H);backdrop(W,H,v);c.restore();c=out
    }
    c.drawImage(bg,0,0,W,H)
    let x=v?75:99,y=v?133:85
    for(let k=0;k<3;k++)box(x+k*14,y-11-k*5,9,24+k*5,4,cyan)
    left(seq.doc.series,x+65,y,26,white,470,800)
    if(!cover)txt(v?'SHORT  /  '+pad(seq.cut):'BÖLÜM  '+seq.doc.episode+'      /      '+pad(i+1)+'  —  '+pad(seq.doc.scenes.length),W-x,y,26,dim,'right')
    const dy=cover?(v?355:370):(v?256:294)
    box(x,dy-3,53,6,3,cyan)
    left(s.label.toLocaleUpperCase('tr-TR'),x+78,dy,27,cyan,560,800)
    const titles=s.title.split('|')
    titles.forEach((part,k)=>left(part,x,dy+(v?105:124)+k*(v?110:121),v?99:102,k?cyan:white,v?900:635,800))
    if(!v&&!cover){
      let n=seq.doc.scenes.length
      for(let a=0;a<n;a++)box(x+a*30,694,21,a===i?15:6,3,a<=i?cyan:line)
    }
    c.save()
    const scale=(v?.842:.936)*(.977+.035*p)*(cover?1.05:1)
    c.translate(v?505:1281,(cover?(v?1150:550):(v?875:480))+4*sin(t*.8))
    c.scale(scale,scale)
    art[s.art]()
    c.restore()
    if(sub){
      if(!v)box(80,869,1760,1.8,0,'#31516b')
      caption(q.text,v?486:960,v?1410:954,v?850:1710,v?45:44)
    }
    if(cover){c.restore();return}
    const a=v?73:96,b=v?1639:1040,L=v?837:1728
    box(a,b,L,5,2,line)
    box(a,b,L*clamp(time/seq.duration),5,2,cyan)
    c.restore()
  }
  return {draw,plan}
})()
if(typeof module!=='undefined')module.exports=Tech
