"""Create an offline three-shot lesson starter from a small production brief."""
import argparse
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit

import yaml

from . import fields, load, read, require, text

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
REQUIRED = "id template title product revision language target_seconds question answer stop parts sources"


def validate(brief):
    fields(brief, REQUIRED, "Bölüm formu")
    missing = set(REQUIRED.split()) - brief.keys()
    require(not missing, "Eksik alanlar • " + ", ".join(sorted(missing)))
    require(isinstance(brief["id"], str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}", brief["id"]),
            "id için küçük İngilizce harf, rakam, tire ve alt çizgi kullan.")
    require(brief["template"] in ("ders-sablonu", "esp32"), "template için ders-sablonu veya esp32 seç.")
    require(brief["language"] in ("tr", "pl"), "language için tr veya pl seç.")
    require(type(brief["target_seconds"]) is int and 1 <= brief["target_seconds"] <= 600,
            "target_seconds için 1–600 saniye seç.")
    for key, limit in [("title",55), ("product",32), ("revision",12), ("question",104),
                       ("answer",104), ("stop",104)]:
        require(text(brief[key],limit) and brief[key].isprintable(), f"{key} en fazla {limit} karakter.")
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


def start(form, root=Path("episodes")):
    brief = read(form)
    validate(brief)
    out = root / brief["id"]
    require(not out.exists(), "Bölüm klasörü var. Farklı bir id seç.")
    template = EXAMPLES / brief["template"]
    model = template / "parcalar.yaml"
    base, _, _ = load(template / "bolum.yaml")
    pl = brief["language"] == "pl"
    labels = ("PYTANIE", "BEZPIECZEŃSTWO", "KONTROLA") if pl else ("SORU", "GÜVENLİK", "KONTROL")
    subject = brief["product"] + " / " + brief["revision"]
    shots = []
    for i, (name, field) in enumerate([("giris","question"),("dur","stop"),("kontrol","answer")]):
        # Only borrow framing and geometry. No inherited claims, code or voice settings.
        view = base["shots"][0 if i == 0 else -1]
        shots.append(dict(id=name, section=labels[i], title=brief["title"] if i == 0 else labels[i],
                          stage=list(view["show"]), camera=[list(cam) for cam in view["camera"]],
                          lines=brief["parts"] if i == 0 else [subject],
                          captions=[[brief[field]]], refs=list(brief["sources"])))
    lesson = dict(version=1, title=brief["title"], brand="SAHNE", series="MONTAJ", edition="01",
                  subject=subject, model=model.name, render={**base["render"], "height":720},
                  audio=dict(mode="silent",language=brief["language"]), sources=brief["sources"],
                  stages={}, shots=shots)
    settings = dict(shot="giris", instruction="Soruyu kısa tut ve teknik anlamı koru.",
                    ollama=dict(max_tokens=160))
    checks = [
        f"{subject} • {brief['target_seconds']} sn hedef • {brief['language']}", "",
        "[ ] Soruyla aç • " + brief["question"],
        "[ ] Parçaların adet ve yönünü doğrula • " + ", ".join(brief["parts"]),
        "[ ] Şablonun gerçek ürüne uygunluğunu kontrol et. Montaj adımlarını ekle.",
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
        print("Üç sahnelik taslak •", folder)
        print("Montaj adımlarını ekle. Kontrol listesi •", folder / "kontrol.txt")
    except (ValueError, KeyError, TypeError, OSError, yaml.YAMLError) as exc:
        sys.exit(f"Bölüm oluşturulamadı • {exc}")
