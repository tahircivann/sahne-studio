"""Build a private, voiced copy of the ESP32 lesson on the profile owner's computer."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from . import fields, load, read
from .audio import ffmpeg, mix, plan, wav_bytes
from .export import handoff, proofs
from .voicebox import Voicebox

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT/"web"
LESSON = ROOT/"examples"/"esp32"/"bolum.yaml"


def open_file(path):
    try:
        if sys.platform=="win32":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform=="darwin" else "xdg-open",str(path)],
                             stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except OSError:
        print("Dosyayı elle açabilirsin:",path)


def private_studio(out,profile,publication=None,*,embed=False):
    # Only ever write the private template inside the selected output directory.
    portable = ROOT/"Studio.html"
    if not portable.exists():
        from ..portable import build
        html = build()
    else:
        html = portable.read_text(encoding="utf-8")
    marker = "<script>window.pack="
    if html.count(marker)!=1:
        raise ValueError("Studio.html sürümünü kontrol et.")
    project = json.loads((out/"proje.sahne").read_text(encoding="utf-8"))
    preset = dict(profile=profile, project=project, publication=publication)
    extra = ""
    if publication:
        # Use a distinct local draft key so the editor never restores an unrelated project.
        preset["storage"] = "Sahne-" + hashlib.sha256((out/"proje.sahne").read_bytes()).hexdigest()[:20]
        if (out/"plan.jpg").is_file():
            preset["sheet"] = "data:image/jpeg;base64," + base64.b64encode((out/"plan.jpg").read_bytes()).decode()
        if embed:
            # Bundle only explicit local media from the render folder, never a URL or outside path.
            for field, mime in [("video", "video/mp4"), ("cover", "image/jpeg"), ("srt", "application/x-subrip")]:
                filename = publication.get(field)
                if not filename:
                    continue
                path = (out/filename).resolve(strict=True)
                if path.parent != out.resolve() or path.name != filename:
                    raise ValueError("Paket yalnızca çıktı klasöründeki dosyaları içerebilir.")
                content = base64.b64encode(path.read_bytes()).decode("ascii")
                extra += f'<script type="{mime}" id="{field}Bytes">{content}</script>'
        elif (out/"Anlatim.wav").is_file():
            preset["sound"] = "Anlatim.wav"
        elif (out/"anlatim.wav").is_file():
            preset["sound"] = "anlatim.wav"
    data = json.dumps(preset,ensure_ascii=True,separators=(",",":"))
    html = html.replace(marker,extra+"<script>window.privatePreset="+data.replace("<","\\u003c")+";window.pack=",1)
    (out/"Studio-Ozel.html").write_text(html,encoding="utf-8")


def timeline(doc):
    fps = doc["render"]["fps"]
    frames = [0]
    texts = []
    for shot in doc["shots"]:
        for cue in shot["cues"]:
            texts.append(cue["text"])
            frames.extend(shot["start"]+round(cue[k]*fps) for k in ("start","end"))
    frames.append(doc["frames"])
    return dict(fps=fps,frames=frames,texts=texts)


def time_filter(source,target):
    # Map every caption onset AND offset, leaving pauses between utterances.
    if source["texts"]!=target["texts"] or source["fps"]!=target["fps"]:
        raise ValueError("Hazır görüntü ile metinler uyuşmuyor. render: full seç.")
    old,new = source["frames"],target["frames"]
    if len(old)!=len(new) or len(old)!=2+2*len(source["texts"]) or old[0]!=new[0] or new[0]!=0:
        raise ValueError("Zaman çizelgesi uyumsuz.")
    fps = source["fps"]
    terms = []
    for (a,b,c,d) in zip(old,old[1:],new,new[1:]):
        if not (0<=a<b and 0<=c<d):
            raise ValueError("Altyazı aralıkları sıralı ve birbirinden ayrı olmalı.")
        terms.append(f"clip(N-{a},0,{b-a})*{d-c}/{b-a}")
    return (f"settb=1/24000,setpts='({'+'.join(terms)})*{24000//fps}',"
            f"fps={fps}:round=near,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={new[-1]}")


def retime(doc,out,source,video):
    effect = time_filter(source,timeline(doc))
    subprocess.run([ffmpeg(),"-v","error","-nostdin","-i",str(video),"-i",str(out/"ses.m4a"),
                    "-map","0:v:0","-map","1:a:0","-vf",effect,"-threads","3",
                    "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
                    "-c:a","copy","-movflags","+faststart",str(out/"bolum.mp4")],check=True)


def run():
    config_file = ROOT/"voicebox.local.yaml"
    if config_file.exists():
        config = read(config_file)
    else:
        config = {"profile":input("Voicebox profil adı: ").strip()}
    fields(config,"profile port seed timeout render","Voicebox")
    method = config.pop("render","auto")
    if method not in ("auto","fast","full"):
        raise ValueError("render için auto, fast veya full seç.")
    base = ROOT/"video"
    video = base/"dron.mp4"
    source = None
    if method=="fast" or (method=="auto" and video.is_file()):
        source = json.loads((base/"timeline.json").read_text(encoding="utf-8"))
        if hashlib.sha256(video.read_bytes()).hexdigest()!=source["sha256"]:
            raise ValueError("Hazır video değişmiş. Kaynak görüntüyü geri yükle veya render: full seç.")
    ffmpeg()
    doc,parts,anchors = load(LESSON)
    doc["audio"].update(mode="voicebox",voicebox=config)
    cache = ROOT/"output"/".voicebox"
    speaker = Voicebox(config,cache,doc["audio"].get("language","tr"))
    print(f"Profil bulundu • {speaker.name} • Türkçe • Chatterbox Multilingual")
    print("İlk cümle hazırlanıyor. İlk model yüklemesi zaman alabilir.",flush=True)
    clip = speaker.clip(doc["shots"][0]["captions"][0][-1])
    preview = cache/"prova.wav"
    preview.write_bytes(wav_bytes(clip))
    print("Ses provası:",preview)
    open_file(preview)
    choice = input("Ses doğruysa üretmek için Enter, çıkmak için Q: ").strip().lower()
    if choice:
        print("Yalnızca prova üretildi.")
        return
    out = Path(tempfile.mkdtemp(prefix="Dron-",dir=ROOT/"output"))
    print("Özel çıktı klasörü:",out,flush=True)
    plan(doc,LESSON.parent,out,voice=speaker)
    handoff(doc,parts,out)
    print("Proje hazır. Müzik ve anlatım birleştiriliyor.",flush=True)
    mix(doc,out,WEB)
    if source:
        print("Görüntü ve altyazılar yeni ses sürelerine uyarlanıyor…",flush=True)
        retime(doc,out,source,video)
    else:
        from .render import Design, movie
        design = Design(doc,parts,anchors)
        proofs(design,out)
        movie(design,out)
    from .publish import write_page
    from .film import build as film_project
    publication = write_page(doc, LESSON.parent, out)
    film_project(out)
    private_studio(out, speaker.name, publication)
    print("YouTube metinleri •",out/"YouTube.html")
    print("Hazır •",out/"bolum.mp4")
    print("Studio-Ozel.html → Şablonlar → Voicebox")
    print("Bu klasörde kişisel ses verisi var. Herkese açık depoya yükleme.")
    open_file(out)
    return out


if __name__=="__main__":
    try:
        run()
    except KeyboardInterrupt:
        sys.exit("Durduruldu. Tamamlanan cümleler korunuyor.")
    except Exception as exc:
        sys.exit(f"Üretim durdu • {exc}")
