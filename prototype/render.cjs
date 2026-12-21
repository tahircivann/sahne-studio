// Çalıştırma: node render.cjs ornek.json cikti.mp4 dikey Tema.mp3
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),{once}=require('node:events');
const [file='ornek.json',out='cikti.mp4',ratio='dikey',audio]=process.argv.slice(2);
(async()=>{
 const options={headless:true};
 if(process.env.CHROME_PATH)options.executablePath=process.env.CHROME_PATH;
 const browser=await chromium.launch(options);
 let proc;
 try{
  const page=await browser.newPage();
  await page.setContent(fs.readFileSync(path.join(__dirname,'Studyo.html'),'utf8'));
  const dur=await page.evaluate(([data,ratio])=>{
    plan=validate(data);$('ratio').value=ratio==='yatay'?'y':'d';$('ratio').dispatchEvent(new Event('change'));
    return total()
  },[JSON.parse(fs.readFileSync(file,'utf8')),ratio]);
  const fps=30;
  proc=spawn('ffmpeg',['-hide_banner','-loglevel','error','-n','-f','image2pipe','-framerate',String(fps),'-c:v','png','-i','pipe:0',...(audio?['-i',audio,'-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','160k','-af','apad']:[]),'-t',String(dur),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',out],{stdio:['pipe','ignore','inherit']});
  let error;
  proc.stdin.on('error',e=>error=e);proc.on('error',e=>error=e);
  let done=new Promise(resolve=>proc.once('close',resolve));
  for(let i=0;i<Math.ceil(fps*dur);i++){
   const data=await page.evaluate(t=>{draw(t);return cv.toDataURL('image/png').split(',')[1]},i/fps);
   if(error||proc.exitCode!==null)throw error||Error('FFmpeg durdu.');
   if(!proc.stdin.write(Buffer.from(data,'base64')))await once(proc.stdin,'drain')
  }
  proc.stdin.end();if(await done!==0)throw Error('FFmpeg videoyu oluşturamadı.');
  console.log(out,dur,'sn')
 }finally{if(proc&&proc.exitCode===null)proc.kill();await browser.close()}
})().catch(err=>{console.error(err.message);process.exitCode=1})
