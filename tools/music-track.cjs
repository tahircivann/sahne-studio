// Add the bundled score to a silent render. Keep frame padding and visual
// timing independent of the MP3 header. Repeat decoded samples, not packets.
const Score=require('../web/score.js')
const path=require('node:path')
module.exports=function musicTrack(seq){
  const m=Score.settings(seq.doc.music,seq.cut)
  if(!m.enabled||m.volume===0)return ['-an']
  const duration=seq.duration
  const filter=['aloop=loop=-1:size=3840000',
    'atrim=start='+m.offset+':duration='+duration,'asetpts=N/SR/TB',
    'volume='+m.volume/100]
  if(m.fadeIn)filter.push('afade=t=in:st=0:d='+m.fadeIn)
  if(m.fadeOut)filter.push('afade=t=out:st='+Math.max(0,duration-m.fadeOut)+':d='+Math.min(duration,m.fadeOut))
  return ['-i',path.join(__dirname,'../web/ai-002.mp3'),'-map','0:v:0','-map','1:a:0',
    '-af',filter.join(','),'-c:a','aac','-b:a','192k']
}
