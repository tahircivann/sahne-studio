"""Turn a finished lesson into a Studio project whose scenes are the film's own shots.

Run on any render folder that holds bolum.mp4 and proje.sahne:
    python -m tools.lesson.film output/dron-01
"""
import base64
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote

from .audio import ffmpeg

NAME = "film.sahne"
EPISODE = '<script id="episode" type="application/json">'
# studio.py serves finished lessons only from direct subfolders of this directory
# whose names match FOLDER (see film_folder there).
OUTPUT = Path(__file__).resolve().parents[2]/"output"
FOLDER = re.compile(r"[\w-][\w.-]{0,95}")


def frame_rate(video):
    # imageio-ffmpeg ships without ffprobe, so read the rate from the stream header.
    info = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", "-i", str(video)],
                          capture_output=True, text=True, errors="replace").stderr
    found = re.search(r"Video:.*?(\d+(?:\.\d+)?) fps", info)
    if not found:
        raise ValueError("Filmin kare hızı okunamadı.")
    return float(found.group(1))


def publication(out):
    """The texts of YouTube.html in a render folder, or None."""
    try:
        page = (out/"YouTube.html").read_text(encoding="utf-8")
        return json.loads(page.split(EPISODE, 1)[1].split("</script>", 1)[0])
    except (OSError, IndexError, ValueError):
        return None


def build(out):
    out = Path(out)
    video, project = out/"bolum.mp4", out/"proje.sahne"
    if not video.is_file() or not project.is_file():
        raise ValueError("Klasörde bolum.mp4 ve proje.sahne bulunmalı.")
    data = json.loads(project.read_text(encoding="utf-8"))
    page = publication(out)
    if page and len(page.get("scenes", [])) == len(data["scenes"]):
        # Chapters on YouTube follow scene titles, so the shots carry the chapter names. The texts
        # stay with the project when it is edited, for the YouTube page of the new MP4.
        for scene, (_, title) in zip(data["scenes"], page["scenes"]):
            scene["baslik"] = str(title)[:78]
        data["publication"] = {k: str(page.get(k) or "") for k in ("title", "description", "tags", "comment", "footer")}
    fps = frame_rate(video)
    first = 0
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        for i, scene in enumerate(data["scenes"]):
            frames = round(scene["sure"]*fps)
            clip = Path(tmp)/f"{i:02d}.mp4"
            # Re-encode every shot so each clip starts on its own first frame. Studio exports by
            # seeking frame by frame; a keyframe every 2 s makes each seek about 4x faster.
            subprocess.run([ffmpeg(), "-v", "error", "-nostdin", "-ss", f"{first/fps:.6f}", "-i", str(video),
                            "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "20", "-g", str(round(2*fps)), "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", str(clip)], check=True)
            scene["tip"] = "film"
            scene["pic"] = "data:video/mp4;base64," + base64.b64encode(clip.read_bytes()).decode("ascii")
            first += frames
    # The film already shows its captions, progress line and transitions.
    data.update(captions=False, progress=False, fade=False)
    folder = out.resolve()
    if folder.parent == OUTPUT.resolve() and FOLDER.fullmatch(folder.name):
        # Until the project is edited, the finished film is its video for YouTube.
        url = "output/" + quote(folder.name) + "/"
        # Studio keeps the user's own recordings of this project in output/<folder>/takes/.
        data["folder"] = folder.name
        data["video"] = dict(src=url+"bolum.mp4", filename=folder.name+".mp4", label="Bitmiş film",
                             cover=url+"kapak.jpg" if (out/"kapak.jpg").is_file() else "")
    target = out/NAME
    target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return target


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Kullanım: python -m tools.lesson.film <çıktı klasörü>")
    try:
        print("Film projesi hazır •", build(sys.argv[1]))
    except (subprocess.CalledProcessError, ValueError, KeyError, OSError) as exc:
        sys.exit(f"Film projesi oluşturulamadı • {exc}")
