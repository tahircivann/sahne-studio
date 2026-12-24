"""Create an offline lesson from a small production brief.

Without steps it writes the three-shot starter of a template. With steps it writes one shot
per assembly step from named cameras and moves, so no coordinates or camera numbers are needed.
"""
import argparse
import copy
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit

import yaml

from . import fields, load, read, require, text
from .geometry import assemble
from .shots import Scene

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
REQUIRED = "id title product revision language target_seconds question answer stop parts sources"
OPTIONAL = "template model series headline steps"
STEP = "group title section lines say camera move labels hide"


def headline(brief):
    """The opening title: the form's headline, or the title broken into two even lines."""
    if "headline" in brief:
        return brief["headline"]
    words = brief["title"].split()
    if len(brief["title"]) <= 16 or len(words) < 2:
        return brief["title"]
    cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return " ".join(words[:cut]) + "\n" + " ".join(words[cut:])


def sentences(rows, where):
    require(isinstance(rows, list) and 1 <= len(rows) <= 12, where + " için 1–12 cümle yaz")
    out = []
    for row in rows:
        row = [row] if isinstance(row, str) else row
        require(isinstance(row, list) and 1 <= len(row) <= 2 and text(row[0], 104) and text(row[-1], 180),
                where + " cümlesi en fazla 104 karakter. Okunuş için [metin, okunuş] yaz.")
        out.append(list(row))
    return out


def validate(brief, folder):
    fields(brief, REQUIRED + " " + OPTIONAL, "Bölüm formu")
    missing = set(REQUIRED.split()) - brief.keys()
    require(not missing, "Eksik alanlar • " + ", ".join(sorted(missing)))
    require(isinstance(brief["id"], str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}", brief["id"]),
            "id için küçük İngilizce harf, rakam, tire ve alt çizgi kullan.")
    require(("template" in brief) != ("model" in brief), "template veya model alanlarından yalnızca birini yaz.")
    if "template" in brief:
        require(brief["template"] in ("ders-sablonu", "esp32"), "template için ders-sablonu veya esp32 seç.")
    else:
        model = brief["model"]
        require(isinstance(model, str) and model.endswith((".yaml", ".yml")) and "/" not in model and "\\" not in model
                and model not in ("bolum.yaml", "anlatim.yaml") and (folder / model).is_file(),
                "model için formla aynı klasördeki parça dosyasının adını yaz, örn. parcalar.yaml.")
    require(brief["language"] in ("tr", "pl"), "language için tr veya pl seç.")
    require(type(brief["target_seconds"]) is int and 1 <= brief["target_seconds"] <= 600,
            "target_seconds için 1–600 saniye seç.")
    for key, limit in [("title",55), ("product",32), ("revision",12), ("question",104),
                       ("answer",104), ("stop",104)]:
        require(text(brief[key],limit) and brief[key].isprintable(), f"{key} en fazla {limit} karakter.")
    require("series" not in brief or (text(brief["series"], 44) and brief["series"].isprintable()),
            "series en fazla 44 karakter.")
    require("headline" not in brief or (text(brief["headline"], 40) and len(brief["headline"].splitlines()) <= 2),
            "headline en fazla 40 karakter ve iki satır.")
    parts = brief["parts"]
    require(isinstance(parts,list) and 1 <= len(parts) <= 5 and
            all(text(part,45) and part.isprintable() for part in parts), "1–5 parça grubu yaz.")
    sources = brief["sources"]
    require(isinstance(sources,dict) and sources, "En az bir kaynak ekle.")
    for name, value in sources.items():
        require(text(name,32) and text(value,2048) and value.startswith("https://"), "HTTPS kaynağı gir.")
        url = urlsplit(value)
        require(url.hostname and url.username is None and not any(c.isspace() for c in value),
                "Kullanıcı bilgisi içermeyen bir kaynak adresi gir.")
    steps = brief.get("steps", [])
    require(isinstance(steps, list) and len(steps) <= 30, "steps en fazla 30 adım olabilir.")
    for i, step in enumerate(steps, 1):
        where = f"{i}. adım"
        fields(step, STEP, where)
        group = step.get("group")
        require((isinstance(group, str) or isinstance(group, list) and 1 <= len(group) <= 6
                 and all(isinstance(g, str) for g in group)) and text(step.get("title"), 55)
                and len(step["title"].splitlines()) <= 2,
                where + " için group (bir ad veya en fazla 6 adlık liste) ve en fazla iki satırlı title yaz.")
        require("section" not in step or text(step["section"], 32), where + " section en fazla 32 karakter.")
        require("lines" not in step or (isinstance(step["lines"], list) and 1 <= len(step["lines"]) <= 5
                and all(text(x, 45) for x in step["lines"])), where + " için 1–5 madde yaz.")
        require("hide" not in step or (isinstance(step["hide"], list) and all(isinstance(g, str) for g in step["hide"])),
                where + " hide bir grup listesi olmalı.")
        sentences(step.get("say"), where)


def view(scene, targets, shown):
    """The step's default camera: the whole model first, then close, from below when it is hidden."""
    others = [g for g in shown if g not in targets]
    if not others:
        return "genel"
    target = targets[0] if len(targets) == 1 else list(targets)
    low = all(scene.under(g, others) for g in targets)
    return {"preset": "alttan-yakin" if low else "yakin", "target": target}


def planned(brief, labels, subject, refs, scene):
    """Opening question, one shot per step, the stop condition and the final check."""
    shots, shown = [], []
    for i, step in enumerate(brief["steps"], 1):
        where = f"{i}. adım"
        shown = [g for g in shown if g not in step.get("hide", [])]
        targets = [step["group"]] if isinstance(step["group"], str) else step["group"]
        for group in targets:
            require(group in scene.points, f"{where} • modelde böyle bir grup yok: {group}")
            if group not in shown:
                shown.append(group)
        # Copies, so each shot has its own lists: the YAML writer would otherwise emit aliases, which load() refuses.
        shot = dict(id=f"adim-{i:02d}", section=step.get("section", labels[3]), title=step["title"],
                    lines=list(step.get("lines", [subject])), stage=list(shown),
                    camera=copy.deepcopy(step["camera"]) if "camera" in step else view(scene, targets, shown))
        move = step.get("move", "yerine-otur")
        if move != "yok":
            shot["moves"] = {group: copy.deepcopy(move) for group in targets}
        if "labels" in step:
            shot["labels"] = copy.deepcopy(step["labels"])
        shot.update(captions=sentences(step["say"], where), refs=list(refs))
        shots.append(shot)
    opening = dict(id="giris", section=labels[0], title=headline(brief), lines=list(brief["parts"]), stage=list(shown),
                   camera="tur", captions=[[brief["question"]]], refs=list(refs))
    stop = dict(id="dur", section=labels[1], title=labels[1], lines=[subject], stage=list(shown),
                camera="genel", captions=[[brief["stop"]]], refs=list(refs))
    check = dict(id="kontrol", section=labels[2], title=labels[2], lines=[subject], stage=list(shown),
                 camera={"preset": "genel", "from": [24, 34], "to": [-16, 24]}, captions=[[brief["answer"]]],
                 refs=list(refs))
    return [opening, *shots, stop, check]


def start(form, root=Path("episodes")):
    form = Path(form)
    brief = read(form)
    validate(brief, form.parent)
    out = root / brief["id"]
    require(not out.exists(), "Bölüm klasörü var. Farklı bir id seç.")
    base = None
    if "model" in brief:
        model = form.parent / brief["model"]
    else:
        template = EXAMPLES / brief["template"]
        model = template / "parcalar.yaml"
        base, _, _ = load(template / "bolum.yaml")
    pl = brief["language"] == "pl"
    labels = (("PYTANIE", "BEZPIECZEŃSTWO", "KONTROLA", "MONTAŻ") if pl
              else ("SORU", "GÜVENLİK", "KONTROL", "MONTAJ"))
    subject = brief["product"] + " / " + brief["revision"]
    refs = list(brief["sources"])
    if base is not None and "steps" not in brief:
        shots = []
        for i, (name, field) in enumerate([("giris","question"),("dur","stop"),("kontrol","answer")]):
            # Only borrow framing and geometry. No inherited claims, code or voice settings.
            view = base["shots"][0 if i == 0 else -1]
            shots.append(dict(id=name, section=labels[i], title=headline(brief) if i == 0 else labels[i],
                              stage=list(view["show"]), camera=[list(cam) for cam in view["camera"]],
                              lines=brief["parts"] if i == 0 else [subject],
                              captions=[[brief[field]]], refs=list(refs)))
    else:
        parts, _, anchors = assemble(read(model))
        shots = planned(brief, labels, subject, refs, Scene(parts, anchors))
    render = {**base["render"], "height": 720} if base else dict(height=720, fps=24, accent="#48e4d2", highlight="#ff7853")
    lesson = dict(version=1, title=brief["title"], brand="SAHNE", series=brief.get("series", labels[3]),
                  edition="01", subject=subject, model=model.name, render=render,
                  audio=dict(mode="silent",language=brief["language"]), sources=brief["sources"],
                  stages={}, shots=shots)
    settings = dict(shot="giris", instruction="Soruyu kısa tut ve teknik anlamı koru.",
                    ollama=dict(max_tokens=160))
    checks = [
        f"{subject} • {brief['target_seconds']} sn hedef • {brief['language']}", "",
        "[ ] Soruyla aç • " + brief["question"],
        "[ ] Parçaların adet ve yönünü doğrula • " + ", ".join(brief["parts"]),
        *(f"[ ] {i}. adım gerçek montaj sırasına uyuyor mu? • {step['title']}".replace("\n", " ")
          for i, step in enumerate(brief.get("steps", []), 1)),
        "[ ] Şablonun gerçek ürüne uygunluğunu kontrol et. Montaj adımlarını ekle." if not brief.get("steps")
        else "[ ] Modeldeki ölçü ve konumları gerçek ürünle karşılaştır.",
        "[ ] Durma koşulunu göster • " + brief["stop"],
        "[ ] Son karede kontrol et • " + brief["answer"],
        "[ ] Temsili çizim ile fiziksel testi ayır. Sesi, süreyi ve özel bilgileri denetle.",
        "", "Ürün sürümünü kaynaklarla karşılaştır.",
        *(f"[ ] {key} • {url}" for key,url in brief["sources"].items())
    ]
    root.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        for name, data in [("bolum.yaml",lesson), ("anlatim.yaml",settings)]:
            (folder / name).write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False,
                                                       width=110), encoding="utf-8")
        (folder / model.name).write_bytes(model.read_bytes())
        (folder / "kontrol.txt").write_text("\n".join(checks)+"\n", encoding="utf-8")
        load(folder / "bolum.yaml")
        require(not out.exists(), "Bölüm klasörü var. Farklı bir id seç.")
        folder.rename(out)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YAML formundan yeni bir 3D ders başlat")
    parser.add_argument("form", type=Path)
    try:
        folder = start(parser.parse_args().form)
        steps = len(read(folder / "bolum.yaml")["shots"])
        print(f"{steps} sahnelik taslak •", folder)
        print("Kontrol listesi •", folder / "kontrol.txt")
    except (ValueError, KeyError, TypeError, OSError, yaml.YAMLError) as exc:
        sys.exit(f"Bölüm oluşturulamadı • {exc}")
