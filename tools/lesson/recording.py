"""Match a local, continuous soundtrack to the full 3D lesson in the original frame rate."""
from pathlib import Path
import subprocess

from . import number, read, require
from .audio import RATE, ffmpeg, stamp, wav_bytes


def decode(path):
    import numpy as np
    # Only open a local media file. Never follow URLs or playlists embedded in an input.
    path = Path(path).resolve(strict=True)
    require(path.is_file(), "Ses veya video dosyasını seç.")
    data = subprocess.run([ffmpeg(), "-nostdin", "-v", "error", "-protocol_whitelist", "file",
        "-format_whitelist", "matroska,webm,mov,mp4,m4a,3gp,3g2,mj2,wav,mp3,flac,ogg,aac",
        "-i", str(path), "-map", "0:a:0", "-vn", "-t", "601", "-ar", str(RATE), "-ac", "1",
        "-f", "s16le", "-"], stdout=subprocess.PIPE, check=True).stdout
    samples = np.frombuffer(data, dtype="<i2") / 32768
    require(0 < len(samples) <= RATE * 600 and abs(samples).max() > .001,
            "Kayıt sessiz veya 10 dakikadan uzun.")
    return samples


def align(doc, timing, samples, out):
    import numpy as np
    fps = doc["render"]["fps"]
    spf = RATE // fps
    total = (len(samples) + spf - 1) // spf
    shots = doc["shots"]
    require(isinstance(timing, dict) and set(timing) == {s["id"] for s in shots},
            "Zaman dosyasındaki sahneler bölümle eşleşmiyor.")

    def frame(t):
        require(number(t, 0, 600), "Zamanı saniye cinsinden gir.")
        return round(t * fps)

    rows = [timing[s["id"]] for s in shots]
    require(all(isinstance(row, list) and len(row) == len(s["captions"]) + 1
                for s, row in zip(shots, rows)), "Her sahne için başlangıç ve her cümle için bir aralık gir.")
    starts = [frame(row[0]) for row in rows] + [total]
    require(starts[0] == 0, "İlk sahne 0 saniyede başlamalı.")
    pcm = np.pad(samples, (0, total * spf - len(samples)))
    subs = []
    for shot, row, start, end in zip(shots, rows, starts, starts[1:]):
        name = shot["id"]
        require(fps <= end - start <= 60 * fps, f"{name} süresi 1–60 sn olmalı.")
        cues = []
        last = start
        for times, cap in zip(row[1:], shot["captions"]):
            require(isinstance(times, list) and len(times) == 2, f"{name} için başlangıç ve bitiş gir.")
            a, b = map(frame, times)
            require(last <= a < b <= end, f"{name} altyazı sırası veya süresi hatalı.")
            last = b
            cues.append(dict(start=(a-start)/fps, end=(b-start)/fps, text=cap[0]))
            subs.append(f"{len(subs)+1}\n{stamp(a/fps)} --> {stamp(b/fps)}\n{cap[0]}\n")
        shot.update(start=start, frames=end-start, cues=cues, wav=wav_bytes(pcm[start*spf:end*spf]))
    doc["frames"] = total
    doc["audio"].update(mode="recording", music=0)
    (out/"altyazi.srt").write_text("\n".join(subs), encoding="utf-8")
    (out/"anlatim.wav").write_bytes(wav_bytes(pcm))


def plan_recording(doc, recording, timing, out):
    align(doc, read(timing), decode(recording), out)


def encode(out):
    subprocess.run([ffmpeg(), "-nostdin", "-v", "error", "-i", str(out/"anlatim.wav"),
                    "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k",
                    str(out/"ses.m4a")], check=True)
