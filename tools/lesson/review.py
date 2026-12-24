"""Suggest narration edits for a single shot without mutating the source lesson."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

import yaml

from .. import assistant_local as ai
from . import fields, load, read, require, text

CACHE = Path("output") / ".lesson-review"


def compact(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def context(shot):
    return {"başlık": shot["title"], "bilgiler": shot["lines"],
            "metin": {f"c{i}": cap[0] for i, cap in enumerate(shot["captions"], 1)}}


def prepare(doc, config):
    fields(config, "shot instruction ollama", "Anlatım")
    shot = next((s for s in doc["shots"] if s["id"] == config.get("shot")), None)
    require(shot is not None, "YAML içinde geçerli bir shot kimliği seç.")
    instruction = ai.string(config.get("instruction"), "instruction", 400)
    opts = config.get("ollama", {})
    fields(opts, "model temperature seed context max_tokens timeout threads", "ollama")
    opts = {"max_tokens": 256, **opts}
    # Resolve environment defaults before constructing the cache key.
    opts["model"] = ai.generation_options(opts)[0]
    editable = {f"c{i}": {"type": "string", "maxLength": 104}
                for i, cap in enumerate(shot["captions"], 1) if len(cap) == 1}
    require(editable, "Bütün cümlelerin özel okunuşu var. Bu satırlar düzenlemeye kapalı.")
    language = {"tr": "Türkçe", "pl": "Lehçe"}[doc["audio"].get("language", "tr")]
    system = (f"{language} video editörüsün. Yalnızca {', '.join(editable)} satırlarını düzenle. "
              "Anlamı ve teknik bilgileri koru. Yorum veya yeni bilgi ekleme. "
              "Her satıra 90 karakterden kısa tek bir tam cümle yaz. Sonuna nokta, soru veya ünlem işareti koy. "
              "Sadece şemaya uygun JSON ver.")
    prompt = compact({"istek": instruction, "sahne": context(shot)})
    return shot, (opts, system, prompt, ai.obj(**editable))


def validate(answer, schema):
    require(isinstance(answer, dict) and set(answer) == set(schema["required"]),
            "Önerinin cümle kimlikleri eşleşmiyor.")
    require(all(text(value, 104) and value.isprintable() for value in answer.values()),
            "Her öneri 1–104 karakterlik tek bir satır olmalı.")
    require(all(value.strip().endswith((".", "!", "?", "…")) for value in answer.values()),
            "Öneride bitmemiş cümle var. Daha kısa bir anlatım iste.")
    return {k: v.strip() for k, v in answer.items()}


def suggest(request, cache, refresh=False):
    started = time.monotonic()
    key = hashlib.sha256(compact(request).encode()).hexdigest()
    entry = cache / f"{key}.json"
    usage = dict(model_calls=0, input_tokens=0, output_tokens=0, cache_hit=False)
    if entry.is_file() and not refresh:
        require(entry.stat().st_size <= 16000, "Öneri kaydı geçersiz. --refresh kullan.")
        try:
            answer = validate(json.loads(entry.read_text(encoding="utf-8")), request[-1])
        except ValueError as exc:
            raise ValueError("Öneri kaydı bozuk. --refresh kullan.") from exc
        usage["cache_hit"] = True
    else:
        usage.update(model_calls=1, input_tokens=None, output_tokens=None)
        answer = validate(ai.generate(*request, usage=usage), request[-1])
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as tmp:
            tmp.write(compact(answer).encode())
        os.replace(tmp.name, entry)
    usage["seconds"] = round(time.monotonic() - started, 4)
    return answer, usage


def caution(before, after, language):
    """Conservative editing checks, not a substitute for technical review."""
    numbers = r"\d+(?:[.,]\d+)*"
    if re.findall(numbers, before) != re.findall(numbers, after):
        return "Sayı değişti."
    if before.rstrip().endswith("?") != after.endswith("?"):
        return "Soru biçimi değişti."
    if language == "tr":
        possibility = r"(?:[ae]bilir\w*|\b(?:olası|ihtimal|mümkün|muhtemel)\w*)\b"
        direction = r"\b(?:sağ|sol|ön|arka|üst|alt|ters|ileri|geri)\b"
    else:
        possibility = r"\b(?:może|mogą|możliw\w*|prawdopodob\w*)\b"
        direction = r"\b(?:lewo|prawo|góra|dół|przód|tył)\b"
    if re.search(possibility, before, re.I) and not re.search(possibility, after, re.I):
        return "Olasılık ifadesi kayboldu."
    if re.findall(direction, before.lower()) != re.findall(direction, after.lower()):
        return "Yön ifadesi değişti."
    return None


def write_draft(recipe, out, shot_id, answer, usage):
    # Strip the derived visibility lists added by load().
    for scene in recipe["shots"]:
        scene.pop("show", None)
    shot = next(s for s in recipe["shots"] if s["id"] == shot_id)
    rows = ["Sahne • " + shot_id, "", "ÖNCE  |  ÖNERİ"]
    for i, cap in enumerate(shot["captions"], 1):
        if len(cap) == 2:
            rows.append(f"{i}. {cap[0]}  |  Özel okunuş korundu.")
        else:
            revised = answer[f"c{i}"]
            rows.append(f"{i}. {cap[0]}  |  {revised}")
            warning = caution(cap[0], revised, recipe["audio"].get("language", "tr"))
            if warning:
                rows.append(f"   İncele • {warning} Taslakta özgün cümle korundu.")
            else:
                cap[0] = revised
    # The copy can be checked or previewed without any private speech service.
    recipe["audio"].pop("voicebox", None)
    recipe["audio"]["mode"] = "silent"
    recipe["model"] = "parcalar.yaml"
    rows.extend(["", "Yayından önce teknik bilgileri, yönleri ve güvenlik ifadelerini kontrol et."])
    (out / "bolum.yaml").write_text(
        yaml.safe_dump(recipe, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    (out / "karsilastirma.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (out / "olcum.json").write_text(json.dumps(usage, indent=2) + "\n", encoding="utf-8")


def review(path, config, out=None, refresh=False, cache=CACHE):
    doc, _, _ = load(path)
    shot, request = prepare(doc, read(config))
    opts, system, prompt, _ = request
    if out is None:
        print("Önizleme • İstek gönderilmedi.")
        print(system, prompt, sep="\n")
        print(f'{opts["model"]} • en fazla {opts["max_tokens"]} çıktı tokenı')
        return
    require(not out.exists(), "Çıktı klasörü var. Yeni bir ad gir.")
    parts = (path.resolve().parent / doc["model"]).read_bytes()
    answer, usage = suggest(request, cache, refresh)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)
        (folder / "parcalar.yaml").write_bytes(parts)
        # The draft starts from the file as written: presets stay presets, nothing derived leaks in.
        write_draft(read(path), folder, shot["id"], answer, usage)
        load(folder / "bolum.yaml")
        require(not out.exists(), "Çıktı klasörü var. Yeni bir ad gir.")
        folder.rename(out)
    print((out / "karsilastirma.txt").read_text(encoding="utf-8"))
    print("Önbellekten alındı." if usage["cache_hit"] else "Yerel model önerisi.")
    inp, gen = (usage[k] if usage[k] is not None else "bilinmiyor"
                for k in ("input_tokens", "output_tokens"))
    print(f'Giriş {inp} • Çıkış {gen} token • {usage["seconds"]:.3f} sn • {out}')
    return usage


def main():
    parser = argparse.ArgumentParser(description="Tek sahne anlatımını incele ve yerel öneri al")
    parser.add_argument("recipe", type=Path, help="Kaynak bolum.yaml")
    parser.add_argument("--config", type=Path, help="Öneri ayarları, varsayılan anlatim.yaml")
    parser.add_argument("--out", type=Path, help="Yeni taslak klasörü. Verilmezse yalnızca isteği göster")
    parser.add_argument("--refresh", action="store_true", help="Önbellekteki öneriyi yenile")
    args = parser.parse_args()
    if args.refresh and args.out is None:
        parser.error("--refresh için --out gerekli")
    review(args.recipe, args.config or args.recipe.with_name("anlatim.yaml"), args.out, args.refresh)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, IndexError, OSError, yaml.YAMLError) as exc:
        sys.exit(f"Öneri hazırlanamadı • {exc}")
