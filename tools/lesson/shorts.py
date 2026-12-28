"""Vertical YouTube Shorts cut from a finished episode.

yayin.yaml lists them. Each Short takes whole, adjacent shots of bolum.mp4:

    shorts:
      - shots: [ozyineleme]
        title: "Python'da özyineleme sınırı: 1000"
        hook: "Özyineleme\\nsınırı: 1000"
        description: Derin bir DFS neden çöker?
        cta: Tam çözüm kanalda

The frame is 1080 × 1920: the hook on top, the shot's stage in the middle, large subtitles below.
A shot you recorded in Studio speaks with your own voice: the newest take in out/takes/, cleaned as Studio does.
The shot then runs as long as the take, its picture holds the last frame, and its subtitles follow your pauses.
Shorts are made with the episode, or again for a finished folder:

    python -m tools.lesson.shorts examples/kodlama/ada-sayisi/bolum.yaml output/ada-sayisi
"""
import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import fields, require, text
from .audio import ffmpeg

WIDTH, HEIGHT = 1080, 1920
# Where a shot's picture sits in the 1920 × 1080 episode: the stage, or the grid half of a split shot.
STAGE, GRID_SPLIT = (744, 107, 1112, 802), (1004, 150, 852, 752)
BOX = (0, 480, 1080, 960)
LONGEST = 180
RATE = 48000
TAKE = re.compile(r"sahne-\d{2}-\d{8}-\d{6}(-\d{1,3})?\.(webm|ogg|m4a|mp3|wav|flac|aac)")
FILE = re.compile(r"shorts/\d{2}-[a-z0-9_-]{1,40}\.mp4")


def check(entries, doc, fps, starts, end, hashtags):
    """The Shorts of yayin.yaml with their files and times in the episode."""
    require(isinstance(entries, list) and len(entries) <= 12, "shorts en fazla 12 öğelik bir liste olmalı")
    order = [s["id"] for s in doc["shots"]]
    bounds = starts + [end]
    tags = " ".join(["#Shorts"] + ["#" + t.lstrip("#") for t in hashtags if t.lstrip("#").lower() != "shorts"])
    out = []
    for i, entry in enumerate(entries, 1):
        require(isinstance(entry, dict), f"short {i}: shots, title ve description yaz")
        fields(entry, "shots title hook description cta", f"short {i}")
        shots = entry.get("shots")
        shots = [shots] if isinstance(shots, str) else shots
        require(isinstance(shots, list) and shots and all(s in order for s in shots), f"short {i}: shots içinde sahne kimlikleri yaz")
        first = order.index(shots[0])
        require(shots == order[first:first+len(shots)], f"short {i}: sahneler bölümdeki sırayla ve art arda olmalı")
        start, stop = bounds[first]/fps, bounds[first+len(shots)]/fps
        require(stop-start <= LONGEST, f"short {i}: en fazla {LONGEST} saniye olmalı, şu an {stop-start:.0f}")
        title, desc = entry.get("title"), entry.get("description", "")
        hook = entry.get("hook") or " ".join(doc["shots"][first]["title"].split())
        cta = entry.get("cta", "Tam çözüm kanalda")
        require(text(title, 100), f"short {i}: title en fazla 100 karakter")
        require(isinstance(desc, str) and len(desc) <= 4500, f"short {i}: description en fazla 4500 karakter")
        require(text(hook, 48) and len(hook.splitlines()) <= 2, f"short {i}: hook en fazla 2 satır ve 48 karakter")
        require(cta == "" or text(cta, 60), f"short {i}: cta en fazla 60 karakter")
        out.append(dict(title=title, description="\n\n".join(filter(None, [desc.strip(), tags])), hook=hook, cta=cta,
                        shots=shots, start=start, duration=stop-start, file=f"shorts/{i:02d}-{shots[0][:40]}.mp4"))
    return out


def captions(path):
    rows = []
    for block in path.read_text(encoding="utf-8").strip().split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        a, b = (sum(float(x)*m for x, m in zip(t.strip().replace(",", ".").split(":"), (3600, 60, 1))) for t in lines[1].split("-->"))
        rows.append((a, b, " ".join(lines[2:])))
    return rows


def video_info(video):
    info = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", "-i", str(video)], capture_output=True, text=True, errors="replace").stderr
    size = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", info)
    rate = re.search(r"Video:.*?(\d+(?:\.\d+)?) fps", info)
    require(size and rate, "Filmin boyutu veya kare hızı okunamadı.")
    return int(size.group(1)), int(size.group(2)), float(rate.group(1))


class Frame:
    """The parts of a Short frame that only change with the shot or the caption."""

    def __init__(self, doc):
        from .coding import ui
        self.ui = ui
        opts = doc["render"]
        self.accent = opts.get("accent", "#48e4d2")
        self.brand, self.series = doc.get("brand", ""), doc.get("series", "")
        self.edition = doc.get("edition", "")
        y, x = np.ogrid[0:HEIGHT, 0:WIDTH]
        glow = np.exp(-((x-540)/620)**2-((y-900)/700)**2)
        base, light = (np.array(list(bytes.fromhex(c[1:]))) for c in opts.get("background", ["#08111e", "#1c333c"]))
        self.back = Image.fromarray(np.clip(base+glow[..., None]*light, 0, 255).astype("uint8"))

    def fit(self, g, xy, msg, size, fill, weight, width, anchor="mm"):
        f = self.ui(size, weight)
        while f.getlength(msg) > width and size > 20:
            size -= 2
            f = self.ui(size, weight)
        g.text(xy, msg, font=f, fill=fill, anchor=anchor)

    def base(self, short, chapter):
        image = self.back.copy()
        g = ImageDraw.Draw(image, "RGBA")
        for k, r in enumerate([22, 38, 28]):
            g.rounded_rectangle([60+k*15, 92-r/2, 68+k*15, 92+r/2], 3, self.accent)
        self.fit(g, (122, 92), self.brand, 36, "#f3f6ff", 800, 300, "lm")
        right = "   /   ".join(filter(None, [self.series, self.edition]))
        self.fit(g, (1020, 92), right, 26, "#a3b8c9", 700, 560, "rm")
        lines = short["hook"].splitlines() or [short["hook"]]
        for i, line in enumerate(lines):
            self.fit(g, (540, 232+i*104 if len(lines) > 1 else 282), line, 88, "#f3f6ff" if i == 0 else self.accent, 800, 980)
        self.fit(g, (540, 440), chapter, 34, self.accent, 750, 960)
        if short["cta"]:
            self.fit(g, (540, 1806), short["cta"], 34, "#ccdeeb", 700, 960)
        return image

    def caption(self, image, msg):
        if not msg:
            return
        from .coding import wrap
        g = ImageDraw.Draw(image, "RGBA")
        size = 56
        while True:
            f = self.ui(size, 700)
            lines = wrap(msg, f, 960)
            if len(lines) <= 3 or size <= 36:
                break
            size -= 4
        top = 1600-(len(lines)-1)*size*.63
        for i, line in enumerate(lines):
            box = g.textbbox((540, top+i*size*1.26), line, font=f, anchor="mm")
            g.rounded_rectangle([box[0]-18, box[1]-12, box[2]+18, box[3]+12], 14, (8, 17, 30, 170))
        for i, line in enumerate(lines):
            g.text((540, top+i*size*1.26), line, font=f, fill="#f3f6ff", anchor="mm")


def region(shot):
    if "region" in shot:
        return shot["region"]
    return GRID_SPLIT if shot.get("layout") == "split" else STAGE


def own_takes(out, chapters):
    """The newest own recording of each scene, picked as Studio picks it when the film opens as a project."""
    try:
        rows = json.loads((out/"takes"/"kayitlar.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    found = {}
    for i, name in enumerate(chapters):
        name = name[:78]
        same = [r for r in rows if r.get("baslik") == name]
        # The same scene, or a scene of that name if the film was rebuilt with another order.
        row = ([r for r in same if r.get("scene") == i] or (same if [n[:78] for n in chapters].count(name) == 1 else []) or [None])[-1]
        file = str(row.get("file", "")) if row else ""
        if TAKE.fullmatch(file) and (out/"takes"/file).is_file():
            found[i] = out/"takes"/file
    return found


def decode(path, rate=RATE, filters=None):
    args = [ffmpeg(), "-v", "error", "-nostdin", "-i", str(path), "-ac", "1", "-ar", str(rate)]
    raw = subprocess.run(args+(["-af", filters] if filters else [])+["-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(np.float64)


def levels(x, rate=RATE):
    """Loudness in 10 ms windows and the speech gate, as Studio's Voice.analyse measures them."""
    step = round(rate*.01)
    n = -(-len(x)//step)
    power = np.zeros(n*step)
    power[:len(x)] = x*x
    sizes = np.full(n, step)
    sizes[-1] = len(x)-(n-1)*step
    lv = np.sqrt(power.reshape(n, step).sum(1)/np.maximum(sizes, 1))
    ordered = np.sort(lv)
    hi, lo = ordered[int(n*.96)], ordered[int(n*.15)]
    gate = max(.0012, min(.022, max(hi*.045, min(hi*.18, lo*2.3))))
    return lv, gate, step


def speech_level(x):
    lv, gate, _ = levels(x)
    live = lv[lv > gate]
    return float(np.sqrt(np.mean(live*live))) if live.size else 0


def clean(path):
    """A take after Studio's cleanup: low cut, silence trimmed, level raised, room noise lowered between words."""
    x = decode(path, filters="highpass=f=75:poles=1")
    if not x.size:
        return None
    lv, gate, step = levels(x)
    live = lv >= gate
    found = np.flatnonzero(live)
    if not found.size:
        return None
    a, b = found[0], found[-1]
    start, stop = max(0, (a-12)*step), min(len(x), (b+19)*step)
    out = x[start:stop].copy()
    loud = lv[lv > gate]
    gain = min(16, .125/max(.0001, float(np.sqrt(np.mean(loud*loud))) if loud.size else 0))
    near = live | np.r_[False, live[:-1]] | np.r_[live[1:], False]
    # One envelope step per 10 ms window: it moves towards 1 in speech and .16 in pauses, 2 ms up and 55 ms down.
    env, shape = 1.0, np.empty(len(out))
    for i in range(0, len(out), step):
        k = (start+i)//step
        target = 1 if near[min(k, len(near)-1)] else .16
        m = min(step, len(out)-i)
        c = 1/(RATE*(.002 if target > env else .055))
        shape[i:i+m] = target+(env-target)*(1-c)**np.arange(1, m+1)
        env = shape[i+m-1]
    out *= gain*shape
    over = np.abs(out) > .36
    out[over] = np.sign(out[over])*(.36+.51*np.tanh((np.abs(out[over])-.36)/.51))
    ramp = np.arange(len(out))
    out *= np.minimum(1, np.minimum(ramp/(.005*RATE), (len(out)-1-ramp)/(.012*RATE)))
    return out


def syllables(msg):
    """Turkish syllables: one per vowel; a digit is read as about two."""
    return len(re.findall(r"[aeıioöuüâîû]", msg.lower()))+2*len(re.findall(r"\d", msg))


def features(x, rate):
    """Log mel spectra every 20 ms, normalised per recording: what two readings of the same words share."""
    size, hop = round(rate*.025), round(rate*.02)
    if len(x) < size:
        return np.zeros((1, 40))
    count = 1+(len(x)-size)//hop
    frames = np.lib.stride_tricks.as_strided(x, (count, size), (x.strides[0]*hop, x.strides[0]))*np.hanning(size)
    power = np.abs(np.fft.rfft(frames, 512))**2
    mel = lambda f: 2595*np.log10(1+f/700)
    edges = 700*(10**(np.linspace(mel(80), mel(7600), 42)/2595)-1)
    bins = np.fft.rfftfreq(512, 1/rate)
    bank = np.maximum(0, np.minimum((bins-edges[:-2, None])/(edges[1:-1, None]-edges[:-2, None]),
                                    (edges[2:, None]-bins)/(edges[2:, None]-edges[1:-1, None])))
    out = np.log(power@bank.T+1e-9)
    out = (out-out.mean(0))/(out.std(0)+1e-6)
    return out/np.linalg.norm(out, axis=1, keepdims=True).clip(1e-6)


def follow(voice, reference, times):
    """Where the moments times of reference (16 kHz) fall in voice (48 kHz), reading the same words.

    Dynamic time warping over the spectra: each 20 ms of the take moves 0, 1 or 2 steps through the reference."""
    a, b = features(voice[::3], 16000), features(reference, 16000)
    cost = 1-a@b.T
    n, m = cost.shape
    total = np.full(m, np.inf)
    total[0] = cost[0, 0]
    steps = np.zeros((n, m), np.int8)
    for i in range(1, n):
        options = np.stack([total, np.r_[np.inf, total[:-1]], np.r_[np.inf, np.inf, total[:-2]]])
        steps[i] = options.argmin(0)
        total = cost[i]+options.min(0)
    path, j = np.zeros(n, int), m-1
    for i in range(n-1, -1, -1):
        path[i] = j
        j = max(0, j-int(steps[i, j]))
    return [float(np.searchsorted(path, round(t/.02)))*.02 for t in times]


def retime(voice, cues, reference=None):
    """Move the shot's subtitles onto a take of the same sentences.

    With the episode's own narration of the shot (16 kHz, its cue times relative to it) each sentence break is found
    in the take by following that narration; without it, by speaking time per syllable. Breaks then settle into a pause."""
    if not cues:
        return []
    lv, gate, step = levels(voice)
    live = np.flatnonzero(lv >= gate)
    if not live.size:
        return []
    first, last = live[0]*step/RATE, (live[-1]+1)*step/RATE
    pauses = []
    run = None
    for k in range(live[0], live[-1]+1):
        if lv[k] < gate:
            run = k if run is None else run
        elif run is not None:
            if k-run >= 8:
                pauses.append(((run+k)/2*step/RATE, (k-run)*step/RATE))
            run = None
    breaks = []
    if reference is not None and len(reference) > 16000*.5:
        rl, rg, rs = levels(reference, 16000)
        heard = np.flatnonzero(rl >= rg)
        if heard.size:
            r0, r1 = heard[0]*rs, (heard[-1]+1)*rs
            spoken = voice[round(first*RATE):round(last*RATE)]
            breaks = [first+t for t in follow(spoken, reference[r0:r1], [c[0]-r0/16000 for c in cues[1:]])]
    if len(breaks) != len(cues)-1:
        # A sentence takes speaking time by its syllables; pauses take none.
        spoken = np.cumsum(lv >= gate)*step/RATE
        weight = [max(1, syllables(cue[2])) for cue in cues]
        share = np.cumsum(weight)[:-1]/sum(weight)*spoken[-1]
        breaks = [float(np.searchsorted(spoken, x))*step/RATE for x in share]
    # A break near a pause moves into it, so no word is cut in two.
    for j, t in enumerate(breaks):
        near = [c for c, _ in pauses if abs(c-t) <= .45]
        if near:
            breaks[j] = min(near, key=lambda c: abs(c-t))
    times = [first]+breaks+[last+.25]
    for j in range(1, len(times)):
        times[j] = max(times[j], times[j-1]+.3)
    return [(times[j], min(times[j+1], last+.25) if j+1 < len(cues) else times[j+1], cue[2]) for j, cue in enumerate(cues)]


def parts(doc, out, short, fps, cues, takes):
    """Each shot of a Short: its picture in bolum.mp4, how long it runs, its subtitles and its own voice if recorded."""
    order = [s["id"] for s in doc["shots"]]
    rows = []
    for n, sid in enumerate(short["shots"]):
        a, b = short["bounds"][n], short["bounds"][n+1]
        caps = [(x-a, y-a, msg) for x, y, msg in cues if a-.05 <= x < b-.05]
        row = dict(shot=sid, at=a, frames=round((b-a)*fps), length=b-a, cues=caps, voice=None)
        take = takes.get(order.index(sid))
        voice = clean(take) if take else None
        if voice is not None and len(voice) <= 59.7*RATE:
            length = min(60, max(1, math.ceil((len(voice)/RATE+.2)*10)/10))
            reference = decode(out/"anlatim.wav", 16000)[round(a*16000):round(b*16000)]
            row.update(length=length, voice=voice, cues=retime(voice, caps, reference if np.abs(reference).max(initial=0) > .004 else None) or caps)
        rows.append(row)
    return rows


def soundtrack(doc, out, rows, path):
    """The Short's narration, own takes and episode voice mixed, with the episode's music under it, as audio.mix does."""
    episode = decode(out/"anlatim.wav")
    target = speech_level(episode) or .125
    pieces = []
    for row in rows:
        size = round(row["length"]*RATE)
        piece = np.zeros(size)
        if row["voice"] is not None:
            v = row["voice"]*(target/(speech_level(row["voice"]) or target))
        else:
            v = episode[round(row["at"]*RATE):][:size]
        piece[:min(size, len(v))] = v[:size]
        pieces.append(piece)
    sound = np.concatenate(pieces).astype("<f4")
    seconds = len(sound)/RATE
    raw = path.with_suffix(".f32")
    raw.write_bytes(sound.tobytes())
    volume = doc.get("audio", {}).get("music", 0)
    args = [ffmpeg(), "-v", "error", "-y", "-nostdin", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", str(raw)]
    graph = "[0:a]highpass=f=82,lowpass=f=10000,acompressor=threshold=0.16:ratio=2:attack=10:release=100:makeup=1.4[voice]"
    theme = Path(__file__).resolve().parents[2]/"web"/"tema.mp3"
    if volume and theme.is_file():
        args += ["-stream_loop", "-1", "-i", str(theme)]
        graph += (f";[1:a]volume={volume},afade=t=in:d=0.8,afade=t=out:st={max(0, seconds-2.2)}:d=2.2[theme]"
                  ";[voice][theme]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.92:latency=1[m]")
    else:
        graph += ";[voice]anull[m]"
    subprocess.run(args+["-filter_complex", graph, "-map", "[m]", "-t", f"{seconds:.4f}", "-ar", "48000", "-ac", "2", str(path)], check=True)


def build(doc, out, shorts, log=print):
    """Cut each Short of the episode in out/ to out/shorts/NN-shot.mp4. Shots you recorded speak with your voice."""
    if not shorts:
        return []
    video, srt = out/"bolum.mp4", out/"altyazi.srt"
    require(video.is_file() and srt.is_file(), "Shorts için bolum.mp4 ve altyazi.srt gerekli.")
    # A Blender film keeps a copy without written overlays; a crop of it has no cut-off text.
    video = out/"temiz.mp4" if (out/"temiz.mp4").is_file() else video
    w, h, fps = video_info(video)
    k = h/1080
    cues = captions(srt)
    names = {s["id"]: s for s in doc["shots"]}
    takes = own_takes(out, shorts[0].get("titles") or []) if (out/"anlatim.wav").is_file() else {}
    frame = Frame(doc)
    (out/"shorts").mkdir(exist_ok=True)
    made = []
    for short in shorts:
        target = out/short["file"]
        part = target.with_suffix(".part.mp4")
        rows = parts(doc, out, short, fps, cues, takes)
        counts = [round(r["length"]*fps) for r in rows]
        total = sum(counts)
        own = sum(r["voice"] is not None for r in rows)
        with tempfile.TemporaryDirectory(dir=out/"shorts") as tmp:
            if own:
                sound = Path(tmp)/"ses.wav"
                soundtrack(doc, out, rows, sound)
                audio = ["-i", str(sound)]
            else:
                audio = ["-ss", f"{short['start']:.4f}", "-t", f"{short['duration']:.4f}", "-i", str(video)]
            writer = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                       "-s", f"{WIDTH}x{HEIGHT}", "-r", f"{fps:g}", "-i", "-", *audio,
                                       "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                                       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                                       str(part)], stdin=subprocess.PIPE)
            try:
                done = 0
                for n, (row, count) in enumerate(zip(rows, counts)):
                    shot = names[row["shot"]]
                    x, y, rw, rh = region(shot)
                    scale = min(BOX[2]/rw, BOX[3]/rh)
                    pw, ph = round(rw*scale)//2*2, round(rh*scale)//2*2
                    crop = f"crop={round(rw*k)}:{round(rh*k)}:{round(x*k)}:{round(y*k)},scale={pw}:{ph}:flags=lanczos"
                    # The shot plays once from its start. A longer take holds its last frame, as Studio does.
                    reader = subprocess.Popen([ffmpeg(), "-v", "error", "-nostdin", "-ss", f"{row['at']:.4f}", "-i", str(video),
                                               "-frames:v", str(min(count, row["frames"])), "-vf", crop, "-f", "rawvideo",
                                               "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
                    base = frame.base(short, short["chapters"][n])
                    left, top = (WIDTH-pw)//2, BOX[1]+(BOX[3]-ph)//2
                    key, layer, last = None, None, None
                    for j in range(count):
                        raw = reader.stdout.read(pw*ph*3) if j < row["frames"] else b""
                        if len(raw) == pw*ph*3:
                            last = Image.frombytes("RGB", (pw, ph), raw)
                        t = j/fps
                        msg = next((c for a, b, c in row["cues"] if a <= t < b), "")
                        if msg != key:
                            key, layer = msg, base.copy()
                            frame.caption(layer, msg)
                        image = layer.copy()
                        if last:
                            image.paste(last, (left, top))
                        g = ImageDraw.Draw(image)
                        g.rectangle([0, 1900, WIDTH*(done+j+1)/total, 1920], frame.accent)
                        writer.stdin.write(image.tobytes())
                    reader.stdout.close()
                    reader.wait()
                    done += count
            finally:
                writer.stdin.close()
                writer.wait()
        require(writer.returncode == 0, f"Short yazılamadı: {target.name}")
        part.replace(target)
        short["duration"] = total/fps
        if own:
            short["voice"] = "own" if own == len(rows) else "mixed"
        else:
            short.pop("voice", None)
        log(f"Short • {short['file']} • {short['duration']:.1f} sn" + (f" • kendi sesin {own}/{len(rows)} sahne" if own else ""))
        made.append(target)
    return made


def prepare(doc, publication):
    """Add the shot boundaries and chapter names build needs to the Shorts of a publication."""
    shorts = publication.get("shorts") or []
    scenes = publication["scenes"]
    order = [s["id"] for s in doc["shots"]]
    end = publication["duration"] if "duration" in publication else doc["frames"]/doc["render"]["fps"]
    bounds = [t for t, _ in scenes]+[end]
    for short in shorts:
        first = order.index(short["shots"][0])
        short["bounds"] = bounds[first:first+len(short["shots"])+1]
        short["chapters"] = [scenes[first+n][1] for n in range(len(short["shots"]))]
        short["titles"] = [name for _, name in scenes]
    return shorts


def finish(out, publication):
    """Write YouTube.html again with each Short's final length and voice."""
    from .publish import page
    for short in publication.get("shorts") or []:
        for key in ("bounds", "chapters", "titles"):
            short.pop(key, None)
    (out/"YouTube.html").write_text(page(publication), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Bitmiş bir bölümün Shorts videolarını yeniden üret.")
    parser.add_argument("recipe", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    from . import coding, sinema
    from .film import publication
    from .publish import write_page
    if coding.is_coding(args.recipe):
        doc = coding.load(args.recipe)
    elif sinema.is_sinema(args.recipe):
        doc = sinema.load(args.recipe)
    else:
        from . import load
        doc = load(args.recipe)[0]
    page = publication(args.out)
    require(page and len(page.get("scenes", [])) == len(doc["shots"]), "Klasördeki YouTube.html bu bölüme ait değil.")
    _, _, fps = video_info(args.out/"bolum.mp4")
    # The finished film's own times: the shots start where its chapters start.
    doc["render"]["fps"] = fps
    for shot, (t, _) in zip(doc["shots"], page["scenes"]):
        shot["start"] = round(t*fps)
    doc["frames"] = round(page["duration"]*fps)
    data = write_page(doc, args.recipe.parent, args.out)
    require(data.get("shorts"), "yayin.yaml içinde shorts yok.")
    build(doc, args.out, prepare(doc, data))
    finish(args.out, data)
    print("Hazır •", args.out/"shorts")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, ValueError, OSError) as exc:
        sys.exit(f"Shorts durdu • {exc}")
