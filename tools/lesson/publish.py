"""Generate a standalone YouTube preparation page without embedding recordings or credentials."""
import json
from pathlib import Path

from . import fields, read, require, text

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "web" / "yayin.html"
MARKER = '<script id="episode" type="application/json">{}</script>'


def metadata(doc, folder, *, reference=False):
    path = folder / "yayin.yaml"
    opts = read(path) if path.is_file() else {}
    fields(opts, "title description tags hashtags comment sources chapters reference shorts", "Yayın")
    for key in ["tags", "hashtags"]:
        items = opts.get(key, [])
        require(isinstance(items, list) and all(text(t, 100) for t in items), key + " liste olmalı.")
    titles = opts.get("chapters", {})
    refs = opts.get("sources", {})
    for mapping, allowed in [(titles, {s["id"] for s in doc["shots"]}), (refs, set(doc["sources"]))]:
        require(isinstance(mapping, dict) and set(mapping) <= allowed and
                all(text(v, 120) for v in mapping.values()), "Yayın için sahne ve kaynak adlarını kontrol et.")
    desc = opts.get("description", "")
    title = opts.get("title", doc["title"])
    comment = opts.get("comment", "")
    require(text(title, 100) and isinstance(desc, str) and isinstance(comment, str), "Yayın metni hatalı.")
    if reference:
        timeline = opts["reference"]
        fps, frames = timeline["fps"], timeline["frames"]
        require(len(frames) == len(doc["shots"]) + 1 and frames[0] == 0 and
                all(a < b for a,b in zip(frames, frames[1:])), "Örnek video zamanları hatalı.")
    else:
        fps = doc["render"]["fps"]
        frames = [s["start"] for s in doc["shots"]] + [doc["frames"]]
    scenes = [[start / fps, titles.get(s["id"], " ".join(s["title"].split()))]
              for start, s in zip(frames, doc["shots"])]
    footer = ""
    if refs:
        footer = "Kaynaklar\n" + "\n".join(f"{label} • {doc['sources'][k]}" for k, label in refs.items())
    tags = " ".join("#" + t.lstrip("#") for t in opts.get("hashtags", []))
    data = dict(title=title, description=desc, tags=", ".join(opts.get("tags", [])), comment=comment,
                footer="\n\n".join(filter(None, [footer, tags])), scenes=scenes, duration=frames[-1] / fps)
    if opts.get("shorts") and not reference:
        from .shorts import check
        data["shorts"] = check(opts["shorts"], doc, fps, frames[:-1], frames[-1], opts.get("hashtags", []))
    return data


def page(data):
    template = TEMPLATE.read_text(encoding="utf-8")
    require(template.count(MARKER) == 1, "Yayın sayfası şablonunu kontrol et.")
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace(MARKER, MARKER.replace("{}", encoded))


def write_page(doc, folder, out):
    data = metadata(doc, folder)
    # name is the episode's own title: Studio finds the film of a project opened before it kept these texts.
    data.update(video="bolum.mp4", cover="kapak.jpg" if (out/"kapak.jpg").is_file() else "",
                srt="altyazi.srt", label="Yerel çıktı", name=doc["title"])
    (out/"YouTube.html").write_text(page(data), encoding="utf-8")
    return data


def public_example():
    from . import load
    folder = ROOT/"examples"/"esp32"
    doc, _, _ = load(folder/"bolum.yaml")
    data = metadata(doc, folder, reference=True)
    data.update(video="ESP32-Dron.mp4", cover="ESP32-Kapak.jpg", srt="ESP32-TR.srt",
                label="Orijinal 3D · Türkçe prova")
    return data


if __name__ == "__main__":
    data = public_example()
    output = ROOT/"dist"
    output.mkdir(exist_ok=True)
    (output/"yayin.html").write_text(page(data), encoding="utf-8")
    (ROOT/"web"/"esp32-yayin.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
