'use strict'
const assert=require('node:assert/strict')
const fs=require('node:fs')
const Tech=require('../web/tech.js')
const doc=require('../web/jsyaml.js').load(fs.readFileSync('examples/ai-002/bolum.yaml','utf8'))
const main=Tech.plan(doc)
assert.equal(doc.scenes.length,14)
assert.equal(main.list.length,61)
assert.equal(doc.shorts.length,5)
assert(Math.abs(main.duration-285)<1e-6)
assert(main.list.every(q=>!q.take && q.text && q.len>0 && main.at(q.start)===q))
assert.equal(main.at(main.duration),main.list.at(-1))
const library=Object.fromEntries(main.list.map(q=>[q.id,{id:q.id,text:q.text,duration:1+q.j/2}]))
for(let cut=0;cut<=doc.shorts.length;cut++){
  const seq=Tech.plan(doc,cut,library)
  const intended=cut?doc.shorts[cut-1].cues:main.list.map(q=>q.id)
  assert.deepEqual(seq.list.map(q=>q.id),intended)
  for(const [k,q] of seq.list.entries()){
    assert.equal(q.take,library[q.id])
    assert.equal(q.start,k?seq.list[k-1].end:0)
    assert.equal(q.len,library[q.id].duration+doc.lead+doc.tail)
    const source=main.list.find(s=>s.id===q.id)
    assert.equal(q.s,source.s)
    assert.equal(q.j,source.j)
  }
  // The closing sentence occurs in every cut. One replacement must retime all six.
  const changed=Tech.plan(doc,cut,{...library,n3:{...library.n3,duration:library.n3.duration+4}})
  assert(Math.abs(changed.duration-seq.duration-4)<1e-6)
  assert.equal(Tech.plan(doc,cut,{n3:{...library.n3,text:'Eski metin.'}}).list.at(-1).take,null)
}
const other=structuredClone(doc)
other.scenes[1].lines.a1='Tekrarlanan anahtar'
assert.throws(()=>Tech.plan(other),/a1/)
doc.shorts[0].cues.push('missing')
assert.throws(()=>Tech.plan(doc,1),/missing/)
console.log('14 sahne, 61 cümle, 5 Shorts ve paylaşılan ses süreleri doğrulandı.')
