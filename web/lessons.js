'use strict';
const Lessons=(()=>{
 const scenes=[
  ['Python ile ilk program','print("Merhaba!")','Merhaba!','print, parantez içindeki metni ekrana yazar.'],
  ['Bir değişken tanımla','isim = "Ada"\nprint(isim)','Ada','Metni isim adlı bir değişkene atadık. Bu kez değişkeni tırnaksız yazdırıyoruz.'],
  ['Metinleri birleştir','isim = "Ada"\nmesaj = "Merhaba, " + isim\nprint(mesaj)','Merhaba, Ada','Artı işareti iki metni birleştirir. Virgülden sonra bir boşluk var.'],
  ['Şimdi sıra sende','isim = "Deniz"\nprint(f"Merhaba, {isim}!")','Merhaba, Deniz!','Tırnağın başına f koy. Süslü parantezlerin içindeki değişkenin değeri metne eklenir.']
 ].map(([baslik,code,result,metin],i)=>({baslik,code,result,metin,etiket:'PYTHON  /  '+(i+1),tip:'code',sure:7}));
 function draw(g,s,u,W,H,p){
  const v=H>W;
  const text=(a,x,y,font,c,w=999)=>{g.font=font;g.fillStyle=c;g.textAlign='left';g.fillText(a,x,y,w)};
  const box=(x,y,w,h,c,r)=>{g.fillStyle=c;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()};
  const wrap=(t,x,y,width,z,limit,col,weight)=>{
   let rows;
   for(;z>10;z--){
    rows=[''];g.font=weight+' '+z+'px Manrope,Arial';
    for(let w of t.split(/\s+/)){const n=rows.length-1,st=rows[n]?rows[n]+' '+w:w;if(rows[n]&&g.measureText(st).width>width)rows.push(w);else rows[n]=st}
    if(rows.length<=limit)break
   }
   rows.forEach((a,i)=>text(a,x,y+i*z*1.25,weight+' '+z+'px Manrope,Arial',col,width))
  };
  const accent=colors[p.color][1],grad=g.createLinearGradient(0,0,W,H);
  grad.addColorStop(0,'#1b1a3b');grad.addColorStop(1,'#0a1424');g.fillStyle=grad;g.fillRect(0,0,W,H);
  const x=v?48:68;
  text(p.brand,x,82,'800 23px Manrope',accent,290);
  text(s.etiket,W-x-211,82,'700 22px Manrope','#cbc5f9',206);
  wrap(s.baslik,x,v?188:232,v?595:448, v?59:64,v?2:3,'white',800);
  if(p.captions)wrap(s.metin,x,v?997:500,v?560:445,v?32:27,v?4:5,'#cbd4f7',530);
  const l=v?44:553,b=v?355:159,w=v?624:660,h=v?521:435;
  box(l+8,b+12,w,h,'#03081b66',24);box(l,b,w,h,'#0a0f1b',24);
  for(let i=0;i<3;i++)box(l+26+i*23,b+25,13,13,['#ff8b89','#ffda7a',accent][i],7);
  text('ders.py',l+116,b+38,'600 20px monospace','#9caec9');
  box(l,b+62,w,1,'#333b51',0);
  let all=s.code.split('\n'),take=Math.ceil(s.code.length*clip((u-.04)/.59)),rows=s.code.slice(0,take).split('\n');
  const z=Math.max(14,Math.min(29,Math.floor((w-94)/Math.max(1,...all.map(a=>a.length))/.62),Math.floor((h-208)/Math.max(1,all.length)/1.4)));
  rows.slice(0,Math.floor((h-188)/(z*1.4))).forEach((a,i)=>{
   const y=b+106+i*z*1.4;text(String(i+1),l+21,y,'500 18px monospace','#72839f');
   text(a+(u<.65&&i===rows.length-1?'▍':''),l+68,y,'600 '+z+'px monospace',i===rows.length-1?accent:'#e3e3ff',w-88)
  });
  box(l+20,b+h-111,w-40,89,'#181f32',14);text('ÇIKTI',l+40,b+h-77,'800 16px Manrope','#a0abca');
  text(u>.66?s.result:'…',l+40,b+h-43,'600 25px monospace','#ffd580',w-80);
  if(s.kaynak)text(s.kaynak,x,H-50,'500 18px Manrope','#cbd4f7',W-130)
 }
 return {scenes,draw}
})();
