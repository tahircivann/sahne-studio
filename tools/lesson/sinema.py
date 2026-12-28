"""Narrated 3D films drawn with Blender: kind: sinema.

    python -m tools.lesson.sinema bolum.yaml --check
    python -m tools.lesson.sinema bolum.yaml --voicebox "Profil adım" --out output/ad
    python -m tools.lesson.sinema bolum.yaml --out output/ad --resume

Narration is recorded first, so every camera move and number lands on its sentence.
Frames are kept in <out>/kareler and never drawn twice; --resume continues a stopped run.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import pickle
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
import yaml

from . import check_render, fields, read, require, text
from .audio import RATE, ffmpeg, plan, wav_bytes
from .export import project
from .render import MUTE, WHITE, font

KIT = Path(__file__).with_name("sinema_kit.py")
WEB = Path(__file__).resolve().parents[2]/"web"
KIND = "sinema"
FULL = (0, 0, 1920, 1080)


def is_sinema(path):
    try:
        data = read(Path(path))
    except (OSError, ValueError, yaml.YAMLError):
        return False
    return isinstance(data, dict) and data.get("kind") == KIND


def load(path):
    path = Path(path).resolve()
    doc = read(path)
    fields(doc, "version kind scenes title brand series edition subject render audio sources cover shots", "Bölüm")
    require(doc.get("version") == 1 and doc.get("kind") == KIND, "version: 1 ve kind: sinema yaz.")
    for key in ("title", "brand", "series", "edition", "subject"):
        require(text(doc.get(key), 100), key+" metni eksik")
    check_render(doc["render"])
    scenes = (path.parent/doc["scenes"]).resolve()
    require(scenes.is_file() and scenes.is_relative_to(path.parent), "scenes bölüm klasöründeki bir .py dosyası olmalı")
    doc["scenes"] = scenes
    source = scenes.read_text(encoding="utf-8")
    seen = set()
    require(isinstance(doc.get("shots"), list) and doc["shots"], "shots listesi eksik")
    for shot in doc["shots"]:
        fields(shot, "id scene section title lines source refs captions pauses region", "Sahne")
        name = shot.get("id")
        require(text(name, 40) and name not in seen, "Her sahneye ayrı bir id ver.")
        seen.add(name)
        shot.setdefault("scene", name)
        require(f"\ndef {shot['scene']}(s):" in source, f"{name}: {scenes.name} içinde def {shot['scene']}(s) yok")
        require(text(shot.get("title"), 60) and text(shot.get("section"), 40), name+": title veya section eksik")
        require(isinstance(shot.get("lines"), list) and all(text(x, 60) for x in shot["lines"]), name+": lines hatalı")
        require(set(shot.get("refs", [])) <= set(doc["sources"]), name+": bilinmeyen kaynak")
        caps = shot.get("captions")
        require(isinstance(caps, list) and caps and all(isinstance(c, list) and 1 <= len(c) <= 2 and all(text(x, 300) for x in c)
                                                         for c in caps), name+": captions hatalı")
        rest = shot.get("pauses", [])
        require(isinstance(rest, list) and len(rest) <= len(caps) and all(type(x) in (int, float) and 0 <= x <= 3 for x in rest),
                name+": pauses her cümle için 0-3 saniye olmalı")
        region = shot.setdefault("region", [352, 0, 1216, 1080])
        require(len(region) == 4 and region[0]+region[2] <= 1920 and region[1]+region[3] <= 1080, name+": region kadraj dışında")
    if "cover" in doc:
        fields(doc["cover"], "scene title", "cover")
        require(f"\ndef {doc['cover']['scene']}(s):" in source, "Kapak sahnesi bulunamadı")
    doc.update(catalog={}, warnings=[])
    return doc


def blender():
    places = [os.environ.get("BLENDER"), shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender"]
    found = next((p for p in places if p and Path(p).is_file()), None)
    require(found, "Blender bulunamadı. Kur veya BLENDER değişkenine yolunu yaz.")
    return found


def job(doc, out, shots, name, height, samples):
    frames = [dict(id=s["id"], scene=s["scene"], frames=s["frames"], cues=s["cues"], **({"only": s["only"]} if "only" in s else {}))
              for s in shots]
    path = out/f"is-{name}.json"
    path.write_text(json.dumps(dict(scenes=str(doc["scenes"]), frames=str(out/"kareler"), fps=doc["render"]["fps"], samples=samples,
                                    width=height*16//9, height=height, shots=frames)), encoding="utf-8")
    log = out/f"blender-{name}.txt"
    with log.open("w") as f:
        code = subprocess.run([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(KIT), "--", str(path)],
                              stdout=f, stderr=subprocess.STDOUT).returncode
    require(code == 0, f"Blender durdu. Ayrıntı: {log}")
    path.unlink()
    log.unlink()


def draw(doc, out, height, samples, workers):
    """Split the shots over Blender processes, longest first, so they finish close together."""
    rows = [[] for _ in range(workers)]
    for shot in sorted(doc["shots"], key=lambda s: -s["frames"]):
        min(rows, key=lambda r: sum(s["frames"] for s in r)).append(shot)
    with ThreadPoolExecutor(workers) as pool:
        for done in [pool.submit(job, doc, out, r, str(i), height, samples) for i, r in enumerate(rows) if r]:
            done.result()


class Overlay:
    """Everything written over the picture. A layer only changes with the caption or the title's fade."""
    def __init__(self, doc):
        self.doc, self.k = doc, doc["render"]["height"]/1080
        self.accent = doc["render"]["accent"]
        w, h = self.size = round(1920*self.k), round(1080*self.k)
        y = np.linspace(0, 1080, h)
        shade = np.clip((y-820)/260, 0, 1)**1.3*185+np.clip((150-y)/150, 0, 1)*105
        self.shade = Image.fromarray(np.dstack([np.zeros((h, w, 3), "uint8"), np.repeat(shade[:, None], w, 1).astype("uint8")]), "RGBA")

    def text(self, g, x, y, msg, size, fill, weight, anchor="lm", limit=1720):
        f = font(round(size*self.k), weight)
        while f.getlength(msg) > limit*self.k and size > 20:
            size -= 1
            f = font(round(size*self.k), weight)
        g.text((x*self.k, y*self.k), msg, font=f, fill=fill, anchor=anchor, stroke_width=0)

    def layer(self, shot, caption, title):
        image = self.shade.copy()
        g = ImageDraw.Draw(image)
        k = self.k
        for i, r in enumerate([20, 34, 26]):
            g.rounded_rectangle([(70+i*13)*k, (56-r/2)*k, (77+i*13)*k, (56+r/2)*k], 3*k, self.accent)
        self.text(g, 122, 56, self.doc["brand"], 30, WHITE, 800)
        self.text(g, 266, 57, shot["section"], 23, self.accent, 800)
        if shot.get("source"):
            self.text(g, 1850, 57, shot["source"], 21, "#c4d3e0", 650, "rm", 1150)
        if title:
            a = round(255*title)
            g.rounded_rectangle([70*k, 128*k, 78*k, 194*k], 4*k, (*bytes.fromhex(self.accent[1:]), a))
            self.text(g, 100, 160, shot["title"], 62, (243, 246, 255, a), 800)
        if caption:
            self.text(g, 960, 994, caption, 46, WHITE, 720, "mm")
        return image

    def key(self, shot, sec):
        caption = next((c["text"] for c in shot["cues"] if c["start"] <= sec < c["end"]), "")
        title = min(1, max(0, (sec-.25)/.35))*min(1, max(0, (4.1-sec)/.4))
        return caption, round(title*8)/8


def picture(out, shot, frame, size):
    image = Image.open(out/"kareler"/shot["id"]/f"{frame:05d}.jpg").convert("RGB")
    return image if image.size == size else image.resize(size, Image.Resampling.LANCZOS)


def encode(doc, out, folder, index):
    """One shot, twice: with the overlay for the film, and clean for Shorts."""
    shot, layers, fps = doc["shots"][index], Overlay(doc), doc["render"]["fps"]
    head = [ffmpeg(), "-v", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % layers.size, "-r", str(fps), "-i", "-",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "17", "-threads", "2"]
    pipes = [subprocess.Popen(head+[str(folder/f"{name}-{index:02d}.mp4")], stdin=subprocess.PIPE) for name in ("bolum", "temiz")]
    key = layer = None
    accent = tuple(bytes.fromhex(layers.accent[1:]))
    w, h = layers.size
    for f in range(shot["frames"]):
        image = picture(out, shot, f, layers.size)
        pipes[1].stdin.write(image.tobytes())
        now = layers.key(shot, f/fps)
        if now != key:
            key, layer = now, layers.layer(shot, *now)
        image.paste(layer, (0, 0), layer)
        ImageDraw.Draw(image).rectangle([0, h-9*layers.k, w*(shot["start"]+f+1)/doc["frames"], h], accent)
        pipes[0].stdin.write(image.tobytes())
    for p in pipes:
        p.stdin.close()
        require(p.wait() == 0, "FFmpeg sahneyi yazamadı")


def effects(doc):
    """Quiet synthetic sounds: a sweep and a low hit on every cut, and rain where a scene asks for it."""
    fps, rng = doc["render"]["fps"], np.random.default_rng(17)
    track = np.zeros(doc["frames"]*RATE//fps+RATE)

    def noise(n, width):
        x = rng.normal(size=n+width)
        c = np.cumsum(np.insert(x, 0, 0))
        y = (c[width:]-c[:-width])[:n]
        return y/max(1e-9, np.abs(y).max())
    for i, shot in enumerate(doc["shots"]):
        at = shot["start"]*RATE//fps
        n = int(.55*RATE)
        if i:
            t = np.linspace(0, 1, n)
            track[at-n:at] += noise(n, 9)*t**3*.085
        t = np.arange(int(1.1*RATE))/RATE
        track[at:at+len(t)] += np.sin(math.tau*(44*t+16*(1-np.exp(-t*9))/9))*np.exp(-t*4.2)*np.clip(t*200, 0, 1)*.2
    return np.clip(track, -1, 1)[:doc["frames"]*RATE//fps]


def mix(doc, out):
    seconds, volume = doc["frames"]/doc["render"]["fps"], doc["audio"].get("music", 0)
    # Without a voice, levelling would lift the quiet music to the loudness of speech.
    level = "" if doc["audio"]["mode"] == "silent" else "loudnorm=I=-14:TP=-1.2:LRA=9,"
    sounds = out/"efekt.wav"
    sounds.write_bytes(wav_bytes(effects(doc)))
    graph = ("[0:a]highpass=f=82,lowpass=f=10000,acompressor=threshold=0.16:ratio=2:attack=10:release=100:makeup=1.4,aresample=48000[v];"
             "[2:a]aresample=48000[e];"
             f"[1:a]volume={volume},afade=t=in:d=0.8,afade=t=out:st={max(0, seconds-2.5)}:d=2.5,aresample=48000[m];"
             "[v][e][m]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.92:latency=1,"+level+"aresample=48000[a]")
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-nostdin", "-i", str(out/"anlatim.wav"), "-stream_loop", "-1", "-i", str(WEB/"tema.mp3"),
                    "-i", str(sounds), "-filter_complex", graph, "-map", "[a]", "-t", f"{seconds:.4f}", "-ac", "2",
                    "-c:a", "aac", "-b:a", "192k", str(out/"ses.m4a")], check=True)
    sounds.unlink()


def cover(doc, out, height, samples):
    spec = doc.get("cover")
    if not spec:
        picture(out, doc["shots"][0], doc["shots"][0]["frames"]//2, (1280, 720)).save(out/"kapak.jpg", quality=95)
        return
    shot = dict(id="kapak", scene=spec["scene"], frames=48, cues=[dict(start=0, end=2)], only=[24])
    if not (out/"kareler"/"kapak"/"00024.jpg").is_file():
        job(doc, out, [shot], "kapak", max(1080, height), max(samples, 48))
    image = picture(out, shot, 24, (1920, 1080))
    x = np.linspace(1, 0, 1920)[None, :]
    dark = Image.fromarray((np.clip((x-.42)/.4, 0, 1)*175).repeat(1080, 0).astype("uint8"))
    image.paste((8, 8, 26), (0, 0), dark)
    g = ImageDraw.Draw(image)
    lines = spec["title"].splitlines()
    for i, line in enumerate(lines):
        size = 230 if i == 0 else 132
        while font(size, 800).getlength(line) > 900:
            size -= 4
        at = (74, 330 if i == 0 else 385+i*150)
        g.text(at, line, font=font(size, 800), fill="#ffd34e" if i == 0 else WHITE, anchor="lm", stroke_width=8, stroke_fill="#0a0a1e")
    image.resize((1280, 720), Image.Resampling.LANCZOS).save(out/"kapak.jpg", quality=95)


def handoff(doc, out):
    fps, scenes, chapters, notes = doc["render"]["fps"], [], [], []
    for i, shot in enumerate(doc["shots"], 1):
        sec = shot["start"]//fps
        chapters.append(f"{sec//60:02d}:{sec % 60:02d} {shot['title']}")
        notes += [f"## {i:02d} • {shot['title']}\n", *("- "+x for x in shot["lines"]), "\n"+" ".join(c[0] for c in shot["captions"])+"\n",
                  *("- "+doc["sources"][k] for k in shot.get("refs", [])), ""]
        scenes.append(dict(tip="type", baslik=shot["title"], etiket=shot["section"], sure=shot["frames"]/fps, metin="  •  ".join(shot["lines"])[:176],
                           speech=" ".join(c["text"] for c in shot["cues"])[:380], kaynak=doc["subject"], enhance=False))
    project(doc, scenes, chapters, notes, out)


def sheet(doc, out):
    shots = doc["shots"]
    image, layers = Image.new("RGB", (1440, 270*((len(shots)+2)//3)), "#08111e"), Overlay(doc)
    for i, shot in enumerate(shots):
        f = int(.8*(shot["frames"]-1))
        frame, layer = picture(out, shot, f, layers.size), layers.layer(shot, *layers.key(shot, f/doc["render"]["fps"]))
        frame.paste(layer, (0, 0), layer)
        image.paste(frame.resize((480, 270), Image.Resampling.LANCZOS), (i % 3*480, i//3*270))
    image.save(out/"plan.jpg", quality=93)


def finish(doc, folder, out):
    parts = out/"parca"
    parts.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda i: subprocess.run([sys.executable, "-m", "tools.lesson.sinema", "--encode", str(i), "--out", str(out)],
                                               cwd=WEB.parent, check=True), range(len(doc["shots"]))))
    mix(doc, out)
    for name in ("bolum", "temiz"):
        listing = parts/f"{name}.txt"
        listing.write_text("".join(f"file '{name}-{i:02d}.mp4'\n" for i in range(len(doc["shots"]))), encoding="utf-8")
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-nostdin", "-f", "concat", "-i", str(listing), "-i", str(out/"ses.m4a"), "-map", "0:v",
                        "-map", "1:a", "-c", "copy", "-movflags", "+faststart", str(out/f"{name}.mp4")], check=True)
    shutil.rmtree(parts)
    from .film import build as film_project
    from .publish import write_page
    from .shorts import build as shorts, finish as shorts_done, prepare
    publication = write_page(doc, folder, out)
    if publication.get("shorts"):
        shorts(doc, out, prepare(doc, publication))
        shorts_done(out, publication)
    film_project(out)


def main():
    p = argparse.ArgumentParser(description="Blender ile anlatımlı 3D film")
    p.add_argument("recipe", type=Path, nargs="?")
    p.add_argument("--out", type=Path)
    p.add_argument("--voicebox", metavar="PROFİL")
    p.add_argument("--check", action="store_true")
    p.add_argument("--resume", action="store_true", help="Aynı klasördeki ses ve karelerle devam et")
    p.add_argument("--voice-only", action="store_true", help="Yalnızca anlatımı ve zamanları hazırla")
    p.add_argument("--draw-height", type=int, choices=[540, 720, 900, 1080], default=1080, help="Blender karelerinin yüksekliği")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--workers", type=int, choices=[1, 2, 3], default=2, help="Aynı anda çalışan Blender sayısı")
    p.add_argument("--encode", type=int, help=argparse.SUPPRESS)
    args = p.parse_args()
    state = args.out/"zaman.pickle" if args.out else None
    if args.encode is not None:
        encode(pickle.loads(state.read_bytes()), args.out, args.out/"parca", args.encode)
        return
    require(args.recipe, "Bölüm YAML dosyasını yaz.")
    doc = load(args.recipe)
    if args.check:
        print(f'{len(doc["shots"])} sahne • {sum(len(s["captions"]) for s in doc["shots"])} cümle • doğrulandı')
        return
    require(args.out, "--out ile bir klasör seç")
    out = args.out = args.out.resolve()
    if args.resume:
        require(state.is_file(), "Bu klasörde devam edilecek bir üretim yok.")
        doc = pickle.loads(state.read_bytes())
    else:
        require(not out.exists(), "Çıktı klasörü var. Yeni bir ad gir veya --resume kullan.")
        if args.voicebox:
            doc["audio"].update(mode="voicebox", voicebox={"profile": args.voicebox})
        out.mkdir(parents=True)
        plan(doc, args.recipe.resolve().parent, out)
        state.write_bytes(pickle.dumps(doc))
        handoff(doc, out)
    print(f'{doc["frames"]} kare • {doc["frames"]/doc["render"]["fps"]:.1f} sn', flush=True)
    if args.voice_only:
        return
    draw(doc, out, args.draw_height, args.samples, args.workers)
    cover(doc, out, args.draw_height, args.samples)
    sheet(doc, out)
    finish(doc, args.recipe.resolve().parent, out)
    print("Hazır •", out)


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, ValueError, KeyError, TypeError, OSError, RuntimeError, yaml.YAMLError) as exc:
        sys.exit(f"Üretim durdu • {exc}")
