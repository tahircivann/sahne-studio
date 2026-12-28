// npm install --no-save @napi-rs/canvas
// node tools/render-tech.cjs output-directory [cut=all] [fps=24] [short-side=1080] [yaml]
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process'),{once}=require('node:events')
const {createCanvas,GlobalFonts}=require('@napi-rs/canvas')
const Tech=require('../web/tech.js')
const [dir='output',target='all',rate='24',size='1080',file='examples/ai-002/bolum.yaml']=process.argv.slice(2)
const doc=require('../web/jsyaml.js').load(fs.readFileSync(file,'utf8'))
// Skia on Linux defaults to the thinnest weight of a variable font.
for(const w of [600,700,800]){
  const face=require('node:child_process').execFileSync('python3',['-c',[
    'from fontTools.ttLib import TTFont',
    'from fontTools.varLib.instancer import instantiateVariableFont',
    'import sys',
    'f=instantiateVariableFont(TTFont(sys.argv[1]),{"wght":int(sys.argv[2])})',
    'f.save(sys.stdout.buffer)'
  ].join('\n'),path.join(__dirname,'../web/manrope.ttf'),String(w)])
  GlobalFonts.register(face,'Manrope'+w)
}
fs.mkdirSync(dir,{recursive:true})
async function run(cut) {
  const seq=Tech.plan(doc,cut),fps=Number(rate)
  const [w,h]=cut?[+size,size*16/9]:[size*16/9,+size]
  const canvas=createCanvas(w,h)
  const name=path.join(dir,cut?'Short-'+cut:'Kodlama')
  console.error(name,seq.duration.toFixed(2))
  if(target==='proof'){
    let last
    for(const cue of seq.list){
      if(cue.i===last)continue
      last=cue.i
      const group=seq.list.filter(q=>q.i===cue.i)
      Tech.draw(canvas,seq,cue.start+.54*(group.at(-1).end-cue.start))
      fs.writeFileSync(name+'-'+(cue.i+1)+'.jpg',canvas.toBuffer('image/jpeg',93))
    }
    return
  }
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',w+'x'+h,'-framerate',rate,'-i','pipe:0',...require('./music-track.cjs')(seq),'-vcodec','libx264','-threads','2','-pix_fmt','yuv420p','-preset','veryfast','-crf','18','-movflags','+faststart',name+'.mp4'],{stdio:['pipe','ignore','inherit']})
  const done=once(ff,'close')
  const frames=Math.ceil(seq.duration*fps-1e-6)
  for(let f=0;f<frames;f++){
    Tech.draw(canvas,seq,f/fps)
    if(!ff.stdin.write(canvas.data())) await once(ff.stdin,'drain')
    if(f%500===0) console.error(f+'/'+frames, new Date().toISOString(), Math.round(process.memoryUsage().rss/1e6))
  }
  ff.stdin.end()
  if((await done)[0])throw Error('FFmpeg')
}
;(async()=>{
  if(target==='all'||target==='proof')for(let k=0;k<=doc.shorts.length;k++)await run(k)
  else await run(+target)
})().catch(err=>{console.error(err);process.exit(1)})
