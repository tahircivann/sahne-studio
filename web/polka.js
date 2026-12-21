/* Parkta Lehçe • deterministic vector animation, no downloaded art or fonts. */
const Polka = (() => {
  const scenes = [
    ['hello', 'Cześć!', 'Merhaba!', 'Selamlaşma', 4],
    ['cat', 'To jest kot.', 'Bu bir kedi.', 'Hayvanlar', 5],
    ['dog', 'To jest pies.', 'Bu bir köpek.', 'Hayvanlar', 5],
    ['ball', 'To jest piłka.', 'Bu bir top.', 'Oyun zamanı', 5],
    ['find', 'Gdzie jest piłka?', 'Top nerede?', 'Soru sor', 5],
    ['here', 'Tutaj!', 'Burada!', 'Cevap ver', 4],
    ['bye', 'Do zobaczenia!', 'Görüşürüz!', 'Vedalaşma', 5]
  ].map(([vurgu, baslik, metin, etiket, sure]) => ({
    tip: 'polka', vurgu, baslik, metin, etiket, sure, speech: baslik
  }));

  const tau = Math.PI * 2, sin = Math.sin, cos = Math.cos;
  const clamp = x => Math.max(0, Math.min(1, x));
  const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x) };
  const navy = '#193959', cream = '#fff9e6', pink = '#ff8271';
  const paths = new Map();
  function draw(g, s, u, W, H, p) {
    const wide = W > H, t = u * s.sure, key = s.vurgu;
    const floor = wide ? 603 : 1037, horizon = floor - 116;
    const mid = wide ? 928 : 355;
    g.save();
    g.beginPath(); g.rect(0,0,W,H); g.clip();
    g.lineCap = g.lineJoin = 'round';
    g.textBaseline = 'middle';
    function paint(fill, stroke, weight, shape) {
      if (fill) {g.fillStyle = fill; shape ? g.fill(shape) : g.fill()}
      if (stroke) {
        g.strokeStyle = stroke; g.lineWidth = weight;
        shape ? g.stroke(shape) : g.stroke()
      }
    }
    function path(d, fill, stroke, weight = 5) {
      if (!paths.has(d)) paths.set(d, new Path2D(d));
      paint(fill, stroke, weight, paths.get(d))
    }
    function oval(x,y,w,h,fill,stroke,weight=5,tilt=0) {
      g.beginPath(); g.ellipse(x,y,w,h,tilt,0,tau); paint(fill,stroke,weight)
    }
    function box(x,y,w,h,r,fill,stroke,weight=4) {
      g.beginPath();g.roundRect(x,y,w,h,r);paint(fill,stroke,weight)
    }
    function at(x,y,scale,rotate,fn) {
      g.save();g.translate(x,y);g.scale(scale,scale);g.rotate(rotate);fn();g.restore()
    }
    function label(str,x,y,size,color,maxWidth,weight=800) {
      g.fillStyle=color;g.textAlign='center';
      g.font=weight+' '+size+'px Manrope,Arial,sans-serif';
      g.fillText(String(str||''),x,y,maxWidth)
    }
    function field(x,y,fill) {
      g.beginPath();g.moveTo(-2,H+5);
      g.lineTo(-2,y);g.bezierCurveTo(W*.42,y+x,W*.78,y-x,W+3,y-14);
      g.lineTo(W+3,H+5);paint(fill)
    }
    function star(x,y,r,fill=cream) {
      at(x,y,r/22,.2*sin(t*3),()=>path('M0 -23 Q2 -2 17 0 Q2 2 0 23 Q-2 2 -17 0 Q-2 -2 0 -23Z',fill))
    }
    function shrub(x,y,scale,fg,bg) {
      at(x,y,scale,0,()=>{
        path('M-97 0C-119 -42 -78 -74 -52 -57C-48 -128 53 -124 57 -62C87 -76 118 -36 98 0Z',bg);
        path('M-98 -7C-109 -59 -68 -63 -46 -44C-40 -104 37 -110 51 -52Q80 -72 103 -29Q102 6 62 6H-63Q-87 5 -98 -7',fg);
        for(let i=0;i<5;i++) oval(-64+i*30,-27-i%3*13,5,11,bg,null,0,i%2?.63:-.58)
      })
    }

    // Layered sky, clouds and meadow stay in the same park across the lesson.
    const sky=g.createLinearGradient(0,0,0,horizon);
    sky.addColorStop(0,'#79d7ff');sky.addColorStop(1,'#e1f7ed');
    g.fillStyle=sky;g.fillRect(0,0,W,H);
    for(let i=0;i<6;i++) at(((i*.317+.1)*W+t*(5+i))%(W+300)-150,
      65+((i*149)%(horizon-106)),.7+.18*(i%4),0,()=>{
        path('M-97 2C-104 -29 -68 -43 -45 -37C-21 -114 60 -80 53 -42C95 -47 111 -11 91 2Z','#ffffffc9')
      });
    at(W-(wide?117:104),wide?132:94,wide?.97:.72,.05*sin(t*2),()=>{
      for(let i=0;i<12;i++){
        g.rotate(tau/12);box(-5,-91,10,21,5,'#fff2a1')
      }
      oval(0,0,57,57,'#ffb74c','#fff0ad',8);
      oval(-3,-6,53,49,'#ffdb68');
      for(const side of [-1,1]){
        oval(side*18,-4,4,8,navy);oval(side*29,10,8,5,'#ff9670')
      }
      path('M-9 10Q0 21 9 10',null,navy,4)
    });
    field(170,horizon-100,'#9bdebf');field(-150,horizon-80,'#62c6ab');
    for(let j=0;j<10;j++)shrub(j*W/8,horizon+6,.74+.1*(j%3),'#46b594','#57c8a9');
    field(65,horizon-7,'#bde779');field(-42,horizon+85,'#98d969');
    field(76,floor+109,'#74c780');
    for(let j=0;j<31;j++){
      const x=(j*197)%W,y=(j*47)%(H-horizon-15)+horizon+21;
      oval(x,y,8+j%6,3,'#509a544a')
    }
    for(let j=0;j<10;j++){
      const x=((j+.2)*.351%1)*W,y=H-22-(j%3)*27;
      at(x,y,.51+(j%4)*.1,.12*sin(t*2+j),()=>{
        path('M0 5V-24',null,'#3b9468',5);
        oval(9,-9,12,5,'#3b9468',null,0,-.55);
        at(0,-29,1,0,()=>{
          for(let k=0;k<6;k++){g.rotate(tau/6);oval(0,10,5,8,j%3?cream:'#ffad99')}
          oval(0,0,7,7,'#ffba42')
        })
      })
    }

    function paw(dog,wave,side) {
      const hue=dog?'#648bcc':'#ffb942';
      g.save();g.scale(side,1);
      const tilt=wave?1.12+sin(t*6)*.26:0;
      at(61,-108,1,tilt,()=>{
        if(wave) {
          path('M-16 13Q-23 -81 6 -93Q31 -108 31 -78L23 9Q14 36 -16 13',hue,navy,6);
          oval(6,-86,32,31,cream,navy,5);oval(5,-81,12,10,pink);
          for(let j=-1;j<2;j++) oval(5+j*13,-98+Math.abs(j)*4,4,5,pink)
        } else {
          path('M-18 -9Q-25 46 -20 65C-10 89 24 79 25 62L23 0',hue,navy,5);
          oval(3,62,24,18,cream,navy,5)
        }
      });
      g.restore()
    }
    function pet(dog,x,y,scale,wave,look) {
      const shift=dog?1.8:0,body=dog?'#729edb':'#ffb645';
      const bob=sin(t*3.1+shift), blink=((t+shift+.4)%3.1);
      const eyeHeight=1-.96*Math.exp(-((blink-1.6)**2)/.004);
      const hop=wave?Math.max(0,1-((t-.52)/.36)**2)*27:0;
      oval(x,y,111*scale,19*scale,'#2c785538');
      at(x,y-hop,scale,0,()=>{
        // Curled tail has its own pivot at the hip.
        const side=dog?1:-1;
        g.save();g.scale(side,1);
        at(56,-55,1,.16*sin(t*4.5+shift),()=>{
          const d='M0 0C74 25 111 -39 84 -73';
          path(d,null,navy,44);path(d,null,body,32);
          path('M90 -50Q90 -65 84 -73',null,cream,32)
        });g.restore();
        // Hind legs, torso, feet and scarf.
        for(const z of [-1,1]) oval(z*63,-40,47,38,body,navy,6);
        path('M-48 -187Q-104 -104 -85 -36Q-73 9 4 -4Q77 3 84 -37Q101 -110 49 -187Z',body,navy,6);
        oval(0,-71,50,59,cream);
        for(const z of [-1,1]) {
          oval(z*65,-16,41,20,cream,navy,6);
          for(const j of [-7,6])oval(z*69+j,-9,2,6,'#cc9e72')
        }
        paw(dog,wave&&!dog,-1);paw(dog,wave&&dog,1);
        path('M-73 -171L73 -171Q82 -132 9 -106Q-78 -129 -73 -171Z',dog?'#ff7466':'#27c4b5',navy,6);
        oval(2,-131,12,12,'#ffdf79',navy,4);
        at(0,-243+4*bob,1,.046*bob+(look?.1*look:0),()=>{
          if(!dog){
            path('M-117 -12Q-141 -165 -101 -140L-27 -90Q0 -95 30 -90L105 -139Q143 -166 118 -13Z',body,navy,7);
            for(const z of [-1,1]){
              g.save();g.scale(z,1);
              path('M60 -81L103 -115L105 -43Z','#fa8979');g.restore()
            }
          }
          path('M-118 -18Q-101 -100 0 -94Q104 -99 120 -15C148 87 70 105 0 103C-80 104 -141 74 -118 -18Z',body,navy,7);
          if(dog) {
            for(const z of [-1,1]){
              g.save();g.scale(z,1);
              at(87,-65,1,.08*sin(t*3+z),()=>{
                path('M-14 -1C4 -35 51 -14 65 34Q90 116 40 122C4 126 2 58 -14 -1','#315689',navy,7)
              });
              g.restore()
            }
            path('M-27 -88Q-4 -94 19 -88C-8 -36 38 3 32 26H-30Q-3 -56 -27 -88',cream)
          }else{
            for(let j=-1;j<=1;j++)oval(j*29,-70,8,18-Math.abs(j)*3,'#dc7433',null,0,j*.21);
            for(const z of [-1,1]){
              g.save();g.scale(z,1);
              path('M97 29L137 19M97 45L140 52',null,navy,4);g.restore()
            }
          }
          oval(0,45,66,47,cream);
          for(const z of [-1,1]) {
            oval(73*z,33,18,10,dog?'#e4959d':'#fa8772');
            at(52*z,1,1,0,()=>{
              g.scale(1,eyeHeight);oval(0,0,24,29,'#fff',navy,4);
              oval(look*6,2,17,22,navy);
              oval(look*6-5,-8,6,6,'#fff')
            })
          }
          path('M-14 24C-14 17 13 17 14 24Q4 44 0 40Q-11 38 -14 24',dog?navy:'#fe8871',navy,4);
          if(key==='find')oval(0,59,8,10,navy);
          else {
            const talk=sin(t*14)>.12&&t<1.6;
            if(talk){oval(0,58,16,16,navy);oval(0,65,11,7,pink)}
            path('M-28 47Q-16 68 0 42Q16 68 28 47',null,navy,5)
          }
        })
      })
    }
    function ball(x,y,r,spin) {
      at(x,y,r/60,spin,()=>{
        oval(0,0,60,60,'#ff7063',navy,6);
        path('M-50 -29Q19 -7 47 -34M-42 40Q17 64 50 30M-9 -58C-38 -18 -29 25 -4 57M24 -53Q-5 -7 32 47',null,'#ae424f',5);
        oval(-28,-28,13,6,'#ffc4ac',null,0,-.58)
      })
    }
    const show=key==='here', search=key==='find', both=search||show||key==='bye'||key==='hello';
    const scale=wide?1:.95;
    if(both){
      const look=search?1:0;
      pet(false,mid-126*scale,floor,.88*scale,key==='hello'||key==='bye',look);
      pet(true,mid+126*scale,floor,.88*scale,key==='bye',-look);
      if(search) {
        label('?',mid,floor-370+9*sin(t*3),92,navy,112);
        for(let j=0;j<3;j++)oval(mid+(j-1)*35,floor+44+4*sin(4*t+j),9,9,u>(j+1)*.25?navy:cream)
      }
    }else if(key==='ball'){
      pet(false,mid-117,floor,.87,false,1);
    }else{
      pet(key==='dog',mid,floor,1.08*scale,true,0)
    }
    if(key==='ball'||show||key==='bye'){
      const r=show?56:key==='bye'?45:69;
      let x=show||key==='bye'?mid:mid+145;
      let height=0;
      if(key==='ball'){
        const ph=(t*.79)%1;
        height=4*ph*(1-ph)*183;
        x+=20*sin(t*2)
      }
      if(show){const ph=clamp(t/1.05);height=4*ph*(1-ph)*87}
      oval(x,floor+22,r*.95-height*.12,13,'#24634144');
      ball(x,floor+16-r-height,r,t*.6);
      if(show||key==='ball'){
        star(x-r-13,floor-height-r*1.6,19+3*sin(t*5));
        star(x+r+16,floor-height-r*.9,15+4*sin(t*4))
      }
    }
    // A lettered speech balloon fits short phrases and longer edited captions.
    const bx=wide?62:42, by=wide?164:182, bw=wide?548:604, bh=wide?357:340;
    const cx=bx+bw/2, bottom=by+bh;
    const tag=String(s.etiket||'Lehçe').toLocaleUpperCase('tr-TR');
    const subtitle=p.captions!==false&&s.metin;
    const rise=(1-smooth(u*9))*12;
    at(0,rise,1,0,()=>{
      box(bx+4,by+10,bw,bh,52,'#1d4b6525');
      box(bx,by,bw,bh,52,cream,navy,5);
      at(bx+bw*(wide?.78:.49),bottom,1,0,()=>{
        path('M-32 -4Q-4 31 40 40Q22 18 27 -4',cream,navy,5);
        box(-37,-12,71,11,1,cream)
      });
      // White over red, matching the Polish flag.
      const tabW=Math.min(388,174+tag.length*9);
      box(cx-tabW/2,by-26,tabW,58,29,navy);
      box(cx-tabW/2+24,by-10,40,26,4,'#ea4263');
      box(cx-tabW/2+24,by-10,40,13,[4,4,0,0],'#fff');
      label(tag,cx+25,by+3,22,'#fff',tabW-97);
      function fitWords(value,y,start,sizeLimit,space,colour,weight){
        const raw=String(value||'').trim();
        if(!raw)return;
        let size=start,rows;
        do{
          g.font=weight+' '+size+'px Manrope,Arial,sans-serif';rows=[''];
          for(const word of raw.split(/\s+/)){
            const at=rows.length-1, full=rows[at]?rows[at]+' '+word:word;
            if(rows[at]&&g.measureText(full).width>bw-62)rows.push(word);else rows[at]=full
          }
          if(rows.length*size*1.08<=space||size<=sizeLimit)break;
          size-=2
        }while(true);
        rows.forEach((v,i)=>label(v,cx,y+(i-(rows.length-1)/2)*size*1.08,size,colour,bw-62,weight))
      }
      fitWords(s.baslik,by+bh*(subtitle?.375:.5),82,18,bh*(subtitle?.49:.72),navy,800);
      if(subtitle){
        box(cx-37,by+bh*.633,74,7,4,'#ff996f');
        fitWords(s.metin,by+bh*.804,39,14,bh*.25,'#146c71',700)
      }
    });
    const badge=wide?57:48;
    g.font='800 24px Manrope,Arial,sans-serif';
    const brand=String(p.brand||'Polski'),width=Math.min(wide?430:390,g.measureText(brand).width+86);
    box(badge,48,width,54,27,'#fff9e6ef');
    at(badge+29,75,1,0,()=>{
      for(let i=0;i<5;i++){g.rotate(tau/5);oval(0,10,6,8,'#fb875f')}
      oval(0,0,6,6,'#ffde65')
    });
    label(brand,badge+width/2+18,75,24,navy,width-69);
    if(s.kaynak)label(s.kaynak,W/2,H-33,18,navy,W-100,700);
    g.restore()
  }
  return {scenes,draw}
})();
