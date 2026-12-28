// Publishing metadata stays in the browser. Times always come from the current
// take lengths, never from a previously exported description.
const YouTubePrep=(()=>{
  const fields={title:'Başlık',description:'Açıklama',tags:'Etiketler',comment:'Sabit yorum'}
  const limits={title:100,description:5000,tags:500,comment:10000}
  const pad=n=>String(n).padStart(2,'0')
  function stamp(seconds){
    const t=Math.floor(seconds+1e-6)
    return (t>=3600?pad(Math.floor(t/3600))+':':'')+pad(Math.floor(t/60)%60)+':'+pad(t%60)
  }
  function chapters(seq){
    if(seq.cut)return []
    const rows=[]
    for(const [index,cue] of seq.list.entries()){
      if(index&&seq.list[index-1].i===cue.i)continue
      const t=Math.floor(cue.start+1e-6)
      // Merge short sections into the preceding chapter, including the tail.
      if((rows.length&&t-rows.at(-1).time<10)||seq.duration+1e-6-t<10)continue
      const name=String(cue.s.chapter||cue.s.title).replace(/[|\s]+/g,' ').trim()
      rows.push({time:t,index,label:stamp(t)+' '+name})
    }
    return rows.length>=3?rows:[]
  }
  function defaults(seq,preset){
    const {doc,cut}=seq
    const base=doc.id===preset?.id?preset:null
    const item=cut?doc.shorts[cut-1]:doc
    const fallback=cut?base?.shorts.find(s=>s.title===item.title):base
    const meta=item.youtube||fallback?.youtube||{}
    const tags=meta.tags||doc.youtube?.tags||base?.youtube?.tags||[]
    const first=seq.list[0].text
    const question=seq.list.find(q=>q.text.endsWith('?'))?.text
    return {
      title:String(meta.title||item.title),
      description:String(meta.description||first+(cut?'\n\n#Shorts':'')),
      tags:Array.isArray(tags)?tags.join(', '):String(tags),
      comment:String(meta.comment||question||'Siz ne düşünüyorsunuz?'),
      include:true
    }
  }
  function bind({getSeq,getPreset,saveFile,seek,saveImage,onSwitch}){
    const $=id=>document.getElementById(id)
    let rows=[],draft,slot,seq,active=false
    const cache=new Map()
    const info=message=>$('ytInfo').textContent=message
    const input=field=>$('yt-'+field)
    function value(field){
      const suffix=field==='description'&&draft.include&&rows.length?'\n\nBölümler\n'+rows.map(r=>r.label).join('\n'):''
      return (draft[field].trim()+suffix).trim()
    }
    function counts(){
      for(const field of Object.keys(fields)){
        const text=value(field)
        const n=field==='tags'?text.split(',').map(s=>s.trim()).filter(Boolean).map(s=>s.includes(' ')?'"'+s+'"':s).join(',').length:text.length
        const bad=(field==='title'&&!text)||n>limits[field]||(['title','description'].includes(field)&&/[<>]/.test(text))
        const counter=$('yt-count-'+field)
        counter.textContent=(bad?'Kontrol et · ':'')+n+' / '+limits[field]
        counter.classList.toggle('warn',bad)
      }
    }
    function save(){
      cache.set(slot,draft)
      counts()
      try{localStorage.setItem(slot,JSON.stringify(draft));info('Metinler bu tarayıcıda saklandı.')}
      catch{info('Kalıcı alan kapalı. Metinleri TXT olarak indir.')}
    }
    async function copy(data){
      if(!data)return info('Önce metin gir.')
      try{await navigator.clipboard.writeText(data)}
      catch{
        const temp=$('ytManual')
        temp.hidden=false;temp.value=data;temp.focus();temp.select()
        let copied=false
        try{copied=document.execCommand('copy')}catch{}
        if(!copied)return info('Seçili metni Ctrl+C veya ⌘C ile kopyala.')
        temp.hidden=true
      }
      info('Panoya kopyalandı.')
    }
    function refresh(){
      if(!active)return
      seq=getSeq()
      const item=seq.cut?seq.doc.shorts[seq.cut-1]:seq.doc
      slot='sahne-youtube/'+seq.doc.id+'/'+(seq.cut?'short-'+seq.cut+'/'+item.title:'main')
      draft=defaults(seq,getPreset())
      let saved=cache.get(slot)
      if(!saved)try{saved=JSON.parse(localStorage.getItem(slot))}catch{}
      for(const key of Object.keys(fields)){
        if(typeof saved?.[key]==='string')draft[key]=saved[key]
        input(key).value=draft[key]
      }
      rows=chapters(seq)
      draft.include=saved?.include!==false
      $('ytInclude').checked=draft.include
      $('ytIncludeLabel').hidden=$('ytChapters').hidden=!rows.length
      $('ytTimes').replaceChildren()
      for(const row of rows){
        const button=document.createElement('button')
        button.textContent=row.label
        button.onclick=()=>seek(row.index)
        $('ytTimes').append(button)
      }
      const done=seq.list.filter(q=>q.take).length
      $('ytCut').textContent=(seq.cut?'Short '+seq.cut+' · 9:16':'Ana video · 16:9')+' · '+stamp(Math.round(seq.duration))
      $('ytTakes').textContent=done+' / '+seq.list.length+' kayıt'+(done<seq.list.length?' · '+(seq.list.length-done)+' cümlede anlatım eksik.':' · Anlatım tamam.')
      $('ytTakes').classList.toggle('warn',done<seq.list.length)
      $('ytCover').textContent=seq.cut?'Dikey kareyi indir':'Bu kareyi kapak olarak indir'
      $('ytCoverHint').textContent=seq.cut?'Shorts için kapak karesini YouTube mobil uygulamasında seçebilirsin.':'Önizlemede istediğin kareye gel. Kapak altyazısız JPEG olarak iner.'
      $('ytManual').hidden=true
      info('Yalnızca seçtiğin metinler kopyalanır. Otomatik yükleme yapılmaz.')
      counts()
    }
    function show(open){
      if(!getSeq()||!onSwitch())return
      active=open
      $('recorder').hidden=active
      $('ytPanel').hidden=$('ytAssets').hidden=!active
      $('publish').setAttribute('aria-pressed',String(active))
      $('publish').textContent=active?'← Cümle kaydına dön':'YouTube’a hazırla'
      $('recordHelp').hidden=active
      refresh()
    }
    $('publish').onclick=()=>{
      const next=active?'':'#youtube'
      if(location.hash===next)show(!active)
      else location.hash=next
    }
    window.addEventListener('hashchange',()=>show(location.hash==='#youtube'))
    for(const field of Object.keys(fields)){
      input(field).oninput=()=>{draft[field]=input(field).value;save()}
      $('yt-copy-'+field).onclick=()=>copy(value(field))
    }
    $('ytInclude').onchange=()=>{draft.include=$('ytInclude').checked;save()}
    $('ytCopyTimes').onclick=()=>copy(rows.map(r=>r.label).join('\n'))
    $('ytSave').onclick=()=>saveFile('youtube.txt',Object.entries(fields).map(([field,label])=>label+'\n'+value(field)).join('\n\n'),'text/plain;charset=utf-8')
    $('ytCover').onclick=saveImage
    return {refresh,start:()=>show(location.hash==='#youtube'),opened:()=>active}
  }
  return {bind,chapters,defaults}
})()
if(typeof module!=='undefined')module.exports=YouTubePrep
