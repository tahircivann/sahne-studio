'use strict'
const assert=require('node:assert/strict')
const fs=require('node:fs')
const Tech=require('../web/tech.js')
const {defaults,chapters}=require('../web/youtube.js')
const doc=require('../web/jsyaml.js').load(fs.readFileSync('examples/ai-002/bolum.yaml','utf8'))
const main=Tech.plan(doc)
const rows=chapters(main)
assert.equal(rows.length,14)
assert.equal(rows[0].time,0)
assert.equal(rows[5].label,'01:23 VS Code’da Agents penceresi')
assert.equal(rows.at(-1).time,275)
const takes={a1:{text:main.list[0].text,duration:14.5}}
const longer=Tech.plan(doc,0,takes)
const moved=chapters(longer)
assert.equal(moved[1].time,Math.floor(longer.list.find(q=>q.id==='b1').start))
assert(moved[1].time>rows[1].time)
// A prior .sahne backup lacks copy fields. Keep its recorded text and timing.
const old=structuredClone(doc)
delete old.youtube
for(const s of old.shorts)delete s.youtube
for(let i=0;i<=doc.shorts.length;i++){
  const plan=Tech.plan(old,i,takes),meta=defaults(plan,doc)
  assert.equal(meta.title,i?doc.shorts[i-1].title:doc.title)
  assert(meta.tags.length>0&&meta.description.length>0&&meta.comment.length>0)
  assert.equal(meta.description.includes('#Shorts'),i!==0)
  if(i)assert.deepEqual(chapters(plan),[])
}
old.id='another-project'
assert.equal(defaults(Tech.plan(old),doc).description,main.list[0].text)
const tight={duration:36,list:[0,6,12,23,30].map((start,i)=>({i,start,s:{title:'Kısım|'+i}}))}
assert.deepEqual(chapters(tight).map(r=>r.time),[0,12,23])
assert.deepEqual(chapters({...tight,duration:25}),[])
console.log('YouTube metinleri, kayıt süreleri, eski yedek ve 5 Shorts doğrulandı.')
