"""Sahne • Python 3.10+ and FFmpeg. Binds only to loopback."""
import io, json, os, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time, wave, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import mimetypes, importlib.util, hashlib, base64
ROOT=Path(__file__).resolve().parent
WEB=ROOT/'web'
# srcdoc inherits the editor policy. Allow only the specific inline publication script.
publication_script=(WEB/'yayin.html').read_text(encoding="utf-8").split('<script>')[-1].split('</script>')[0]
publication_hash=base64.b64encode(hashlib.sha256(publication_script.encode()).digest()).decode()
LOCAL_YAML=ROOT/'studio.local.yaml'
OUT=ROOT/'output'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'.deps'))
from tools import assistant_local, voice_assets
VOICE=ROOT/'voices'/'tr_TR-dfki-medium.onnx'
FF=shutil.which('ffmpeg')
if not FF:
    try:
        import imageio_ffmpeg
        FF=imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: pass
CAN_TTS=VOICE.exists() and Path(str(VOICE)+'.json').exists() and importlib.util.find_spec('piper_tts') is not None
piper=None
speech_lock=threading.Lock()
def speak(text):
    global piper
    if not CAN_TTS: raise ValueError('Ses motoru yok. ses_kur.py ile kurabilirsin.')
    if not isinstance(text,str) or not text.strip() or len(text)>380:raise ValueError('Metin 1–380 karakter olmalı.')
    with speech_lock:
        if piper is None:
            from piper_tts import PiperVoice
            piper=PiperVoice.load(VOICE)
        s=io.BytesIO()
        with wave.open(s,'wb') as wav: piper.synthesize_wav(text,wav)
        return s.getvalue()

jobs={}
lock=threading.RLock()
def clear(job):
    j=jobs.pop(job,None)
    if not j:return
    p=j['proc']
    if p.poll() is None:p.kill();p.wait()
    p.stdin.close()
    j['temp'].cleanup()

def new_job(n,audio,fps=30):
    if not FF:raise ValueError('FFmpeg bulunamadı. kur.py çalıştır.')
    if fps not in (30,60) or not 1<=n<=600*fps or audio[:4]!=b'RIFF' or audio[8:12]!=b'WAVE':raise ValueError('Geçersiz süre veya ses.')
    with lock:
        for key,j in list(jobs.items()):
            if time.monotonic()-j['last']>90:clear(key)
        if len(jobs)>1:raise ValueError('Diğer çıktının tamamlanmasını bekle.')
        key=secrets.token_hex(10)
        tmp=tempfile.TemporaryDirectory(dir=OUT)
        folder=Path(tmp.name)
        (folder/'audio.wav').write_bytes(audio)
        proc=subprocess.Popen([FF,'-loglevel','error','-nostdin','-f','image2pipe','-c:v','mjpeg','-framerate',str(fps),'-i','pipe:0','-f','wav','-i',str(folder/'audio.wav'),'-map','0:v:0','-map','1:a:0','-t',str(n/fps),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-c:a','aac','-b:a','192k','-movflags','+faststart',str(folder/'build.mp4')],stdin=subprocess.PIPE)
        jobs[key]=dict(temp=tmp,proc=proc,total=n,done=0,last=time.monotonic())
        return {'id':key}
def frames(job,start,data):
    with lock:
        j=jobs[job]
        if start!=j['done']:raise ValueError('Kare sırası değişti.')
        i=0
        while i<len(data):
            size=int.from_bytes(data[i:i+4],'big')
            img=data[i+4:i+4+size]
            if j['done']>=j['total'] or len(img)!=size or img[:2]!=b'\xff\xd8' or img[-2:]!=b'\xff\xd9':raise ValueError('Kare alınamadı.')
            j['proc'].stdin.write(img)
            j['done']+=1;i+=size+4
        j['last']=time.monotonic()
        return {'done':j['done']}
def finish(job):
    with lock:
        j=jobs[job]
        if j['done']!=j['total']:raise ValueError('Eksik görüntü.')
        p=j['proc'];p.stdin.close()
        if p.wait(timeout=120):raise ValueError('FFmpeg çıktı üretemedi.')
        filename='Sahne-'+time.strftime('%Y%m%d-%H%M%S')+'-'+job[:5]+'.mp4'
        (Path(j['temp'].name)/'build.mp4').replace(OUT/filename)
        clear(job)
        return {'file':filename}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def headers_out(self,typ,n):
        self.send_response(200);self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(n));self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'sha256-"+publication_hash+"'; connect-src 'self' https://tr.wikipedia.org https://api.crossref.org https://commons.wikimedia.org https://thumb.wikimedia.org https://upload.wikimedia.org; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data: blob: https://thumb.wikimedia.org https://upload.wikimedia.org; media-src 'self' blob: data: https://upload.wikimedia.org; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
    def send(self,data,typ='application/json'):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
        self.headers_out(typ,len(data));self.wfile.write(data)
    def host_ok(self):
        return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
    def do_GET(self):
        if not self.host_ok():return self.send_error(403)
        k=self.path.split('?')[0].lstrip('/') or 'index.html'
        if k=='ai-002.yaml':
            return self.send((ROOT/'examples/ai-002/bolum.yaml').read_bytes(),'text/plain;charset=utf-8')
        if k=='settings.yaml':
            config=LOCAL_YAML if LOCAL_YAML.is_file() else WEB/'studio.yaml'
            if config.stat().st_size>4500000:return self.send_error(413)
            return self.send(config.read_bytes(),'text/plain;charset=utf-8')
        if k=='status':return self.send({'tts':CAN_TTS or voice_assets.available(),'piper':CAN_TTS,'espeak':voice_assets.available(),'whisper':assistant_local.installed(),'mp4':bool(FF)})
        if re.fullmatch('Sahne-[0-9]{8}-[0-9]{6}-[a-f0-9]{5}[.]mp4',k):p=OUT/k
        elif k in {'ai-002.html','ai-002.jpg','ai-002.mp3','score.js','youtube.js','tech.js','narration.js','mp4mux.js','film.js','esp32-yayin.json','yayin.html','esp32-preview.jpg','ESP32-Dron.mp4','ESP32-Kapak.jpg','ESP32-TR.srt','esp32.json','jsyaml.js','recipe.js','workshop.js','jsyaml.LICENSE.txt','studio.yaml','meshio.js','research.js','stock.js','producer.js','motion.js','audio.js','record.js','polka.js','lessons.js','workspace.js','polski.json','blender.sahne','style.css','index.html','app.js','model.js','engine.js','land.json','tema.mp3','manrope.ttf','OFL.txt'}:p=WEB/k
        else:return self.send_error(404)
        if not p.is_file():return self.send_error(404)
        self.headers_out({'js':'text/javascript','ttf':'font/ttf','mp3':'audio/mpeg'}.get(p.suffix[1:]) or mimetypes.guess_type(k)[0] or 'application/octet-stream',p.stat().st_size)
        with p.open('rb') as f:shutil.copyfileobj(f,self.wfile)
    def do_POST(self):
        if not self.host_ok() or self.headers.get('Origin')!='http://'+self.headers['Host'] or self.headers.get('X-Sahne')!='1':return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<=n<=65000000:raise ValueError('Veri boyutu yüksek.')
            b=self.rfile.read(n);cmd,*parts=self.path[1:].split('/')
            if cmd=='ai':
                if len(b)>64000:raise ValueError('Üretim isteği çok uzun.')
                return self.send(assistant_local.request(json.loads(b)))
            if cmd=='plan':return self.send(assistant_local.draft(json.loads(b)['notes']))
            if cmd=='whisper':return self.send(assistant_local.captions(b,parts[0]))
            if cmd=='ses':
                payload=json.loads(b)
                language=payload.get('lang','tr')
                if payload.get('engine')=='piper' and language=='tr':audio=speak(payload['text'])
                elif voice_assets.available() or language!='tr':
                    audio=voice_assets.synthesize(payload['text'],language)
                else:audio=speak(payload['text'])
                return self.send(audio,'audio/wav')
            if cmd=='basla':return self.send(new_job(int(parts[0]),b,int(parts[1]) if len(parts)>1 else 30))
            if cmd=='kare':return self.send(frames(parts[0],int(parts[1]),b))
            if cmd=='bitir':return self.send(finish(parts[0]))
            if cmd=='iptal':
                with lock:clear(parts[0])
                return self.send({})
            self.send_error(404)
        except (BrokenPipeError,ConnectionResetError):
            try:self.send({'error':'FFmpeg bağlantısı kesildi. Terminaldeki hatayı kontrol et.'})
            except OSError:pass
        except Exception as e:self.send({'error':str(e) or 'İşlem tamamlanamadı.'})
def idle_cleanup():
    while True:
        time.sleep(20)
        with lock:
            for k,j in list(jobs.items()):
                if time.monotonic()-j['last']>120:clear(k)
if __name__=='__main__':
    port=int(os.environ.get('SAHNE_PORT',8765))
    srv=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    threading.Thread(target=idle_cleanup,daemon=True).start()
    url=f'http://127.0.0.1:{port}/'
    print('Sahne hazır •',url,'• Çıkmak için Ctrl+C',flush=True)
    if '--open' in sys.argv:webbrowser.open(url)
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        srv.server_close()
        with lock:
            for key in list(jobs):clear(key)
