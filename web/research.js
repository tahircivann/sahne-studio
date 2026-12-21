'use strict';
const Research=(()=>{
 const trim=(v,n=250)=>String(v??'').trim().slice(0,n);
 function safeURL(value,hosts){
  try{
   const url=new URL(value);
   if(url.protocol!=='https:'||url.port||url.username||url.password||url.href.length>2048)return '';
   if(hosts&&!hosts.includes(url.hostname))return '';
   return url.href
  }catch{return ''}
 }
 function plain(html){
  return String(html||'').replace(/<[^>]*>/g,' ').replace(/&(amp|quot|apos|nbsp|lt|gt|#39);/g,(_,s)=>({
   amp:'&',quot:'"',apos:"'",nbsp:' ',lt:'<',gt:'>','#39':"'"
  })[s]).replace(/\s+/g,' ').trim()
 }
 function validDate(v){
  const d=trim(v,10);
  if(!/^(19|20)\d{2}(-\d{2}(-\d{2})?)?$/.test(d))return '';
  const full=(d+'-01-01').slice(0,10),time=new Date(full);
  return Number.isFinite(+time)&&time.toISOString().startsWith(full)?d:''
 }
 function citation(a){
  const source=safeURL(a?.source);if(!source)return null;
  let kind;
  if(/^https:\/\/tr\.wikipedia\.org\/w\/index\.php\?oldid=\d+$/.test(source))kind='wiki';
  else if(a.kind==='paper'&&/^https:\/\/doi\.org\/10\.\d{4,9}\/.+/.test(source))kind='paper';
  else if(a.kind==='manual')kind='manual';
  else return null;
  return {source,kind,title:trim(a.title,180)||new URL(source).hostname,
   original:trim(a.original,600),date:validDate(a.date),publisher:trim(a.publisher,140)}
 }
 function label(ref){
  return ref.kind==='wiki'?'Vikipedi':ref.kind==='paper'?'Crossref':'Ek kaynak'
 }
 function dateLabel(ref){
  return !ref.date?'Tarih eksik':(ref.kind==='wiki'?'Sürüm ':'Yayın ')+ref.date
 }
 function paperURL(topic){
  return 'https://api.crossref.org/works?'+new URLSearchParams({
   'query.bibliographic':topic,rows:8,select:'DOI,title,published,abstract,publisher',filter:'type:journal-article,has-abstract:true'
  })
 }
 function papers(data){
  const results=[];
  for(const item of data?.message?.items||[]){
   const parts=item.published?.['date-parts']?.[0]||[];
   const date=parts.map(n=>String(n).padStart(2,'0')).join('-');
   const original=plain(item.abstract).replace(/^(?:özet|abstract)\s*[:.]?\s*/i,'');
   const ref=citation({kind:'paper',source:'https://doi.org/'+item.DOI,date,
    title:plain(item.title?.[0]),original,publisher:plain(item.publisher)});
   if(ref&&original.length>=25&&!results.some(x=>x.source===ref.source))results.push(ref)
  }
  return results
 }
 async function json(url,signal){
  const r=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal});
  if(!r.ok)throw Error('Kaynağa erişilemedi.');
  const data=await r.json();if(data.error)throw Error('Arama yanıt vermedi.');
  return data
 }
 async function search(topic,signal){
  async function wiki(){
   for(const exact of [false,true]){
    try{
     const data=await json(Producer.searchUrl(topic,exact),signal);
     const found=Producer.rows(data).map(citation).filter(Boolean);
     if(found.length)return found
    }catch(e){if(signal.aborted||exact)throw e}
   }
   return []
  }
  const both=await Promise.allSettled([wiki(),json(paperURL(topic),signal).then(papers)]);
  const failed=both.flatMap((r,i)=>r.status==='rejected'?[i?'Crossref':'Vikipedi']:[]);
  return {found:both.flatMap(r=>r.value||[]),failed}
 }
 // Flag numerical differences as review prompts. Matching units do not prove
 // that the passages refer to the same population, time period or quantity.
 function measurements(text){
  const out=new Map();
  const pattern=/(?:(%|yüzde)\s*)?(\d+(?:[.,]\d+)*)\s*(%|kilometre|km|cm|metre|mm|kg|ton|milyon|milyar|yıl|saat|dakika|gün|°c|mw|kw|m\b)?/giu;
  for(const [,prefix,raw,suffix] of String(text).matchAll(pattern)){
   let unit=prefix?'%':(suffix||'').toLowerCase();
   if(!unit)continue;
   if(unit==='kilometre')unit='km';
   if(unit==='metre')unit='m';
   const n=Number(raw.replace(/\.(?=\d{3}(?:[.,]|$))/g,'').replace(',','.'));
   if(!Number.isFinite(n))continue;
   if(!out.has(unit))out.set(unit,new Set());
   out.get(unit).add(n)
  }
  return out
 }
 function warnings(text,primary,second){
  const alerts=[];
  if(!primary)alerts.push('Ana kaynak eksik.');
  const claims=measurements(text);
  for(const [i,ref] of [primary,second].entries()){
   if(!ref)continue;
   const name=i?'İkinci kaynak':'Ana kaynak';
   if(!ref.date)alerts.push(name+' için tarih eksik.');
   if(!ref.original)alerts.push(name+' için alıntı eksik.');
   const other=measurements(ref.original);
   for(const [unit,values] of claims){
    if(!other.has(unit))continue;
    const differences=[...values].filter(x=>!other.get(unit).has(x));
    if(differences.length)alerts.push(name+' ile sayılar farklı ('+unit+') • '+differences.join(', ')+' / '+[...other.get(unit)].join(', ')+'. Bağlamı kontrol et.')
   }
  }
  if(primary&&second&&primary.source===second.source)alerts.push('İki kayıt aynı kaynağa ait.');
  return [...new Set(alerts)]
 }
 function credits(p){
  const lines=[];let wiki=false;
  for(const [i,s] of p.scenes.entries()){
   const refs=[s.reference,s.comparison].filter(Boolean);
   if(!refs.length&&!s.stock)continue;
   lines.push((i+1)+'. '+s.baslik);
   if(refs.length){
    lines.push('Anlatım • '+(s.speech||s.metin));
    for(const ref of refs){
     wiki||=ref.kind==='wiki';
     lines.push([label(ref),ref.title,ref.publisher,dateLabel(ref)].filter(Boolean).join(' · '),ref.source,'Alıntı • '+ref.original)
    }
    lines.push(...warnings(s.speech||s.metin,s.reference,s.comparison))
   }
   const m=s.stock;
   if(m)lines.push('Wikimedia Commons • '+m.title,'Eser sahibi • '+m.artist,m.source,m.license+' · '+m.terms,
    'Kullanım • '+(m.video?'Sessiz video, sahne süresine göre kesildi veya tekrarlandı.':'Görsel yeniden boyutlandırıldı.')+(s.crop?' Kadraj kırpıldı.':''));
   lines.push('')
  }
  if(wiki)lines.push('Vikipedi yazarları • Seçilen veya uyarlanan metinler için CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/');
  return lines.join('\n')
 }
 return {safeURL,plain,citation,label,dateLabel,paperURL,papers,json,search,warnings,credits}
})();
if(typeof module!=='undefined')module.exports=Research;
