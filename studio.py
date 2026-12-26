"""Sahne • Python 3.10+ and FFmpeg. Binds only to loopback."""
import io, json, os, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time, wave, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import mimetypes, importlib.util, hashlib, base64
from urllib.parse import quote, unquote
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
    if p:
        if p.poll() is None:p.kill();p.wait()
        if p.stdin:p.stdin.close()
    j['temp'].cleanup()

def stale(now):
    # A job that is joining clips sends no requests while FFmpeg works.
    for key,j in list(jobs.items()):
        if not j.get('busy') and now-j['last']>90:clear(key)

def new_job(n,audio,fps=30):
    if not FF:raise ValueError('FFmpeg bulunamadı. kur.py çalıştır.')
    if fps not in (30,60) or not 1<=n<=600*fps or audio[:4]!=b'RIFF' or audio[8:12]!=b'WAVE':raise ValueError('Geçersiz süre veya ses.')
    with lock:
        stale(time.monotonic())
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

# A project made only of film shots needs no frame painting: FFmpeg joins the shots with the new sound.
def film_job(n,audio,fps=30,size=1080):
    if not FF:raise ValueError('FFmpeg bulunamadı. kur.py çalıştır.')
    if fps not in (30,60) or size not in (720,1080,2160) or not 1<=n<=600*fps or audio[:4]!=b'RIFF' or audio[8:12]!=b'WAVE':raise ValueError('Geçersiz süre veya ses.')
    with lock:
        stale(time.monotonic())
        if len(jobs)>1:raise ValueError('Diğer çıktının tamamlanmasını bekle.')
        key=secrets.token_hex(10)
        tmp=tempfile.TemporaryDirectory(dir=OUT)
        (Path(tmp.name)/'audio.wav').write_bytes(audio)
        jobs[key]=dict(temp=tmp,proc=None,total=n,done=0,last=time.monotonic(),clips=[],fps=fps,size=size)
        return {'id':key}
def clip(job,index,count,data):
    with lock:
        j=jobs[job]
        if 'clips' not in j or j.get('busy') or index!=len(j['clips']) or index>=80:raise ValueError('Sahne sırası değişti.')
        if not 1<=count<=60*j['fps'] or j['done']+count>j['total'] or data[4:8]!=b'ftyp':raise ValueError('Film sahnesi alınamadı.')
        path=Path(j['temp'].name)/f'{index:02d}.mp4'
        path.write_bytes(data)
        j['clips'].append((path,count));j['done']+=count;j['last']=time.monotonic()
        return {'done':j['done']}
def join(job):
    with lock:
        j=jobs[job]
        if 'clips' not in j or j.get('busy') or j['done']!=j['total']:raise ValueError('Eksik görüntü.')
        folder,fps,height,clips=Path(j['temp'].name),j['fps'],j['size'],j['clips']
        args,graph=[FF,'-loglevel','error','-nostdin'],[]
        # Each shot plays once from its start and holds its last frame if the scene runs longer.
        for i,(path,count) in enumerate(clips):
            args+=['-i',str(path)]
            graph.append(f'[{i}:v]fps={fps},tpad=stop_mode=clone:stop_duration=60,trim=end_frame={count},setpts=PTS-STARTPTS,'
                         f'scale={height*16//9}:{height}:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1[v{i}]')
        graph.append(''.join(f'[v{i}]' for i in range(len(clips)))+f'concat=n={len(clips)}:v=1:a=0,format=yuv420p[v]')
        args+=['-f','wav','-i',str(folder/'audio.wav'),'-filter_complex',';'.join(graph),'-map','[v]','-map',f'{len(clips)}:a:0',
               '-t',str(j['total']/fps),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','3',
               '-preset','veryfast','-crf','17','-c:a','aac','-b:a','192k','-movflags','+faststart',str(folder/'build.mp4')]
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stderr=subprocess.PIPE)
        j.update(proc=proc,busy=True)
    try:_,err=proc.communicate(timeout=1800)
    except subprocess.TimeoutExpired:
        with lock:clear(job)
        raise ValueError('FFmpeg zaman aşımına uğradı.')
    with lock:
        if jobs.get(job) is not j:raise ValueError('Çıktı iptal edildi.')
        if proc.returncode:
            clear(job)
            raise ValueError('FFmpeg çıktı üretemedi. '+err.decode(errors='replace').strip()[-300:])
        filename='Sahne-'+time.strftime('%Y%m%d-%H%M%S')+'-'+job[:5]+'.mp4'
        (folder/'build.mp4').replace(OUT/filename)
        clear(job)
        return {'file':filename}

# Finished lessons from tools/lesson. Only these files of a direct output/ subfolder are served.
FILM_FILES={'bolum.mp4','kapak.jpg','plan.jpg','altyazi.srt','anlatim.wav','film.sahne'}
EPISODE='<script id="episode" type="application/json">'
# Vertical Shorts cut from a lesson, in its shorts/ folder (tools/lesson/shorts.py).
SHORT=re.compile(r'\d{2}-[a-z0-9_-]{1,40}\.mp4')
def film_folder(name):
    if not re.fullmatch(r'[\w-][\w.-]{0,95}',name):return None
    try:folder=(OUT/name).resolve(strict=True)
    except OSError:return None
    return folder if folder.parent==OUT.resolve() and folder.is_dir() else None
def films():
    rows=[]
    for entry in OUT.iterdir():
        folder=film_folder(entry.name)
        if not folder or not (folder/'bolum.mp4').is_file():continue
        try:
            page=(folder/'YouTube.html').read_text(encoding='utf-8')
            info=json.loads(page.split(EPISODE,1)[1].split('</script>',1)[0])
            scenes=[[float(at),str(title)] for at,title in info['scenes']]
            duration=float(info['duration'])
        except (OSError,IndexError,KeyError,TypeError,ValueError):continue
        url='output/'+quote(entry.name)+'/'
        link=lambda name:url+name if (folder/name).is_file() else ''
        shorts=[dict(title=str(s.get('title') or '')[:100],description=str(s.get('description') or '')[:5000],
                     duration=float(s.get('duration') or 0),video=url+'shorts/'+s['file'][7:],filename=entry.name+'-'+s['file'][7:],
                     voice=s.get('voice') if s.get('voice') in ('own','mixed') else '')
                for s in (info.get('shorts') or []) if isinstance(s,dict) and str(s.get('file','')).startswith('shorts/')
                and SHORT.fullmatch(str(s['file'])[7:]) and (folder/'shorts'/s['file'][7:]).is_file()]
        rows.append(dict({k:str(info.get(k) or '') for k in ('description','tags','comment','footer','name')},heading=heading(folder),
            id=entry.name,title=str(info.get('title') or entry.name),label=str(info.get('label') or 'Yerel çıktı')+' · '+entry.name,
            scenes=scenes,duration=duration,video=url+'bolum.mp4',filename=entry.name+'.mp4',cover=link('kapak.jpg'),
            srt=link('altyazi.srt'),sound=link('anlatim.wav'),sheet=link('plan.jpg'),project=link('film.sahne'),shorts=shorts,
            time=(folder/'bolum.mp4').stat().st_mtime))
    return sorted(rows,key=lambda row:-row['time'])
def heading(folder):
    """The title of the film's editable project, from the first bytes of its large film.sahne."""
    try:
        with (folder/'film.sahne').open('rb') as f:head=f.read(2048).decode('utf-8','ignore')
        found=re.search(r'"title":\s*("(?:[^"\\]|\\.)*")',head)
        return str(json.loads(found.group(1)))[:100] if found else ''
    except (OSError,ValueError):return ''

# The user's own recordings. Each take is also kept as a file in the project's folder, so replacing
# the project in the browser does not lose it, and opening the film again brings the newest back.
TAKE_TYPES={'audio/webm':'webm','audio/ogg':'ogg','audio/mp4':'m4a','audio/x-m4a':'m4a','audio/mpeg':'mp3','audio/mp3':'mp3',
    'audio/wav':'wav','audio/x-wav':'wav','audio/wave':'wav','audio/vnd.wave':'wav','audio/flac':'flac','audio/x-flac':'flac','audio/aac':'aac'}
TAKE_FILE=re.compile(r'sahne-\d{2}-\d{8}-\d{6}(-\d{1,3})?\.(webm|ogg|m4a|mp3|wav|flac|aac)')
take_lock=threading.Lock()
def takes(name):
    folder=film_folder(name)
    if not folder:return []
    try:rows=json.loads((folder/'takes'/'kayitlar.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):return []
    return [r for r in rows if isinstance(r,dict) and isinstance(r.get('scene'),int) and isinstance(r.get('baslik'),str)
            and TAKE_FILE.fullmatch(str(r.get('file',''))) and (folder/'takes'/r['file']).is_file()] if isinstance(rows,list) else []
def keep_take(name,scene,title,kind,data):
    ext=TAKE_TYPES.get(kind.split(';')[0].strip().lower())
    if not ext:raise ValueError('Bu ses türü projeye kaydedilemiyor.')
    if not 0<=scene<80:raise ValueError('Sahne numarası hatalı.')
    if not 0<len(data)<=40000000:raise ValueError('Kayıt boş ya da çok büyük.')
    # A film's own folder, or a folder for a project that has no film yet.
    if not film_folder(name) and re.fullmatch(r'proje-[a-z0-9-]{1,60}',name):(OUT/name).mkdir(exist_ok=True)
    folder=film_folder(name)
    if not folder:raise ValueError('Proje klasörü bulunamadı.')
    with take_lock:
        d=folder/'takes';d.mkdir(exist_ok=True)
        stamp=time.strftime('%Y%m%d-%H%M%S');file=f'sahne-{scene+1:02d}-{stamp}.{ext}';n=1
        while (d/file).exists():n+=1;file=f'sahne-{scene+1:02d}-{stamp}-{n}.{ext}'
        part=d/(file+'.part');part.write_bytes(data);part.replace(d/file)
        rows=takes(name)+[{'scene':scene,'baslik':title[:78],'file':file,'time':round(time.time())}]
        part=d/'kayitlar.json.part';part.write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf-8')
        part.replace(d/'kayitlar.json')
    return {'file':file,'path':f'output/{folder.name}/takes/{file}'}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def headers_out(self,typ,n,status=200,extra=None):
        self.send_response(status);self.send_header('Content-Type',typ)
        for key,value in (extra or {}).items():self.send_header(key,value)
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
        if k=='settings.yaml':
            config=LOCAL_YAML if LOCAL_YAML.is_file() else WEB/'studio.yaml'
            if config.stat().st_size>4500000:return self.send_error(413)
            return self.send(config.read_bytes(),'text/plain;charset=utf-8')
        if k=='status':return self.send({'tts':CAN_TTS or voice_assets.available(),'piper':CAN_TTS,'espeak':voice_assets.available(),'whisper':assistant_local.installed(),'mp4':bool(FF),'takes':True})
        if k=='filmler':return self.send(films())
        if k.startswith('kayitlar/'):return self.send(takes(unquote(k[9:])))
        if k.startswith('output/'):
            parts=k.split('/')
            folder=len(parts)==3 and parts[2] in FILM_FILES and film_folder(unquote(parts[1]))
            if len(parts)==4 and parts[2]=='takes' and TAKE_FILE.fullmatch(parts[3]):
                folder=film_folder(unquote(parts[1]));parts=[parts[0],parts[1],'takes/'+parts[3]]
            if len(parts)==4 and parts[2]=='shorts' and SHORT.fullmatch(parts[3]):
                folder=film_folder(unquote(parts[1]));parts=[parts[0],parts[1],'shorts/'+parts[3]]
            if not folder:return self.send_error(404)
            p=folder/parts[2]
            # A link inside the film folder must not lead out of it.
            if not p.resolve().is_relative_to(folder):return self.send_error(404)
        elif re.fullmatch('Sahne-[0-9]{8}-[0-9]{6}-[a-f0-9]{5}[.]mp4',k):p=OUT/k
        elif k in {'film.js','esp32-yayin.json','yayin.html','esp32-preview.jpg','ESP32-Dron.mp4','ESP32-Kapak.jpg','ESP32-TR.srt','esp32.json','jsyaml.js','recipe.js','workshop.js','jsyaml.LICENSE.txt','studio.yaml','meshio.js','research.js','stock.js','producer.js','motion.js','audio.js','record.js','polka.js','lessons.js','workspace.js','polski.json','blender.sahne','style.css','index.html','app.js','model.js','engine.js','land.json','tema.mp3','manrope.ttf','OFL.txt'}:p=WEB/k
        else:return self.send_error(404)
        if not p.is_file():return self.send_error(404)
        self.send_file(p,{'js':'text/javascript','ttf':'font/ttf','mp3':'audio/mpeg','sahne':'application/json','webm':'audio/webm',
            'ogg':'audio/ogg','m4a':'audio/mp4','flac':'audio/flac','aac':'audio/aac','wav':'audio/wav'}.get(p.suffix[1:]) or mimetypes.guess_type(p.name)[0] or 'application/octet-stream')
    def send_file(self,p,typ):
        # Browsers seek in video with byte ranges. Serve one range or the whole file.
        size=p.stat().st_size;start,end=0,size-1
        found=re.fullmatch(r'bytes=(\d*)-(\d*)',self.headers.get('Range','').strip())
        partial=bool(found and any(found.groups()))
        if partial:
            a,b=found.groups()
            start,end=(int(a),min(size-1,int(b)) if b else size-1) if a else (max(0,size-int(b)),size-1)
            if start>end:
                self.send_response(416);self.send_header('Content-Range',f'bytes */{size}')
                self.send_header('Content-Length','0');self.end_headers();return
        extra={'Accept-Ranges':'bytes'}
        if partial:extra['Content-Range']=f'bytes {start}-{end}/{size}'
        self.headers_out(typ,end-start+1,206 if partial else 200,extra)
        try:
            with p.open('rb') as f:
                f.seek(start);left=end-start+1
                while left>0:
                    chunk=f.read(min(1<<20,left))
                    if not chunk:break
                    self.wfile.write(chunk);left-=len(chunk)
        except (BrokenPipeError,ConnectionResetError):pass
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
            if cmd=='film':return self.send(film_job(int(parts[0]),b,int(parts[1]),int(parts[2])))
            if cmd=='klip':return self.send(clip(parts[0],int(parts[1]),int(parts[2]),b))
            if cmd=='birlestir':return self.send(join(parts[0]))
            if cmd=='kayit':return self.send(keep_take(unquote(parts[0]),int(parts[1]),unquote(self.headers.get('X-Baslik','')),self.headers.get('Content-Type',''),b))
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
                if not j.get('busy') and time.monotonic()-j['last']>120:clear(k)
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
