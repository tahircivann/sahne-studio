"""Optional local assistants. Never fall back to a hosted model."""
import http.client
import io
import importlib.util
import json
import os
import re
from pathlib import Path
import sys
import threading
import wave

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "voices" / "whisper"
sys.path.insert(0, str(ROOT / ".deps" / "whisperlib"))
_whisper = None
_lock = threading.Lock()


def installed():
    return (MODEL / "model.bin").is_file() and importlib.util.find_spec("faster_whisper") is not None


def captions(data, language):
    if language not in {"tr", "pl"} or not installed():
        raise ValueError("Whisper kurulumu veya dil ayarı eksik.")
    with wave.open(io.BytesIO(data)) as wav:
        duration = wav.getnframes() / wav.getframerate()
        if not 0 < duration <= 60 or wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("En fazla 60 sn tek kanallı ses seç.")
        import numpy as np
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768
        if wav.getframerate() != 16000:
            positions = np.arange(round(duration * 16000)) * (wav.getframerate()/16000)
            samples = np.interp(positions, np.arange(samples.size), samples).astype(np.float32)
    global _whisper
    with _lock:
        if _whisper is None:
            from faster_whisper import WhisperModel
            _whisper = WhisperModel(str(MODEL), device="cpu", compute_type="int8",
                                    cpu_threads=2, local_files_only=True)
        segments, _ = _whisper.transcribe(samples, language=language, beam_size=3,
                                          condition_on_previous_text=False)
        rows = []
        for seg in segments:
            start = max(rows[-1]["end"] if rows else 0, round(seg.start, 2))
            end = min(round(duration, 2), round(seg.end, 2))
            if seg.text.strip() and end > start:
                rows.append(dict(start=start, end=end, text=seg.text.strip()))
        return {"cues": rows}


def clean_plan(raw):
    obj = json.loads(raw)
    scenes = obj.get("scenes") if isinstance(obj, dict) else None
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 24:
        raise ValueError("Model 1–24 sahne döndürmeli.")
    clean = []
    for item in scenes:
        if not isinstance(item, dict) or not isinstance(item.get("baslik"), str) or not item["baslik"].strip():
            raise ValueError("Model yanıtında sahne başlığı eksik.")
        scene = {k: item[k].strip()[:n] for k,n in [
            ("baslik",78),("metin",176),("etiket",44),("speech",380),("code",850),("result",82)
        ] if isinstance(item.get(k),str)}
        scene["sure"] = item.get("sure", 6)
        if type(scene["sure"]) not in (int,float) or not 1 <= scene["sure"] <= 60:
            raise ValueError("Model geçersiz süre üretti.")
        kind = item.get("tip")
        scene["tip"] = kind if kind in ("type","date","globe","quote","code") else "type"
        clean.append(scene)
    return dict(title=str(obj.get("title") or clean[0]["baslik"])[:64], scenes=clean)


STORY_TYPES = ("type", "globe", "date", "quote", "code", "ring", "compare", "physics")
SHAPES = ("box", "cylinder", "cone", "sphere")
TEXT = {"type": "string"}


def bounded(value, field, lo, hi, integer=True):
    types = (int,) if integer else (int, float)
    if type(value) not in types or not lo <= value <= hi:
        raise ValueError(f"{field} için {lo}–{hi} aralığında değer gir.")
    return value


def string(value, label, limit, required=True):
    if not isinstance(value, str) or (required and not value.strip()) or len(value) > limit:
        raise ValueError(f"{label} geçersiz. Üst sınır {limit} karakter.")
    return value.strip()


def choices(value, allowed):
    if not isinstance(value, list) or not value or len(value) > len(allowed) or any(x not in allowed for x in value):
        raise ValueError("Desteklenen türler • " + ", ".join(allowed))
    return list(dict.fromkeys(value))


def obj(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def generation_options(options):
    if not isinstance(options, dict):
        raise ValueError("ollama ayarları geçersiz.")
    model = options.get("model", os.environ.get("SAHNE_MODEL", "qwen3:4b-instruct"))
    if not isinstance(model, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]{0,100}(:[a-zA-Z0-9._-]{1,60})?", model) or "cloud" in model.lower():
        raise ValueError("Yalnızca kurulu yerel Ollama modelleri kullanılabilir.")
    timeout = bounded(options.get("timeout", 240), "timeout", 5, 900)
    params = {
        "temperature": bounded(options.get("temperature", .2), "temperature", 0, 2, False),
        "seed": bounded(options.get("seed", 42), "seed", 0, 2147483647),
        "num_ctx": bounded(options.get("context", 4096), "context", 1024, 16384),
        "num_predict": bounded(options.get("max_tokens", 1600), "max_tokens", 64, 8192),
    }
    if "threads" in options:
        params["num_thread"] = bounded(options["threads"], "threads", 1, 64)
    return model, timeout, params


def generate(options, system, prompt, schema, *, usage=None):
    model, timeout, params = generation_options(options)
    body = json.dumps(dict(model=model, system=system, prompt=prompt, format=schema,
                           options=params, stream=False), ensure_ascii=False).encode("utf-8")
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        client.request("POST", "/api/generate", body, {"Content-Type": "application/json"})
        response = client.getresponse()
        if response.status == 404:
            raise ValueError(f"Yerel model bulunamadı. Terminalde ollama pull {model} çalıştır.")
        if response.status != 200:
            raise ValueError(f"Ollama isteği başarısız oldu (HTTP {response.status}). Modeli ve belleği kontrol et.")
        result = json.loads(response.read(256000))
        if result.get("done_reason") == "length":
            raise ValueError("Yanıt yarıda kesildi. max_tokens değerini artır veya daha az öğe iste.")
        answer = json.loads(result["response"])
        if usage is not None:
            for name, key in (("input_tokens", "prompt_eval_count"), ("output_tokens", "eval_count")):
                count = result.get(key)
                usage[name] = count if type(count) is int and count >= 0 else None
        return answer
    except (OSError, http.client.HTTPException) as exc:
        raise ValueError("Yerel Ollama yanıt vermedi. ollama serve ile başlat veya timeout ayarını kontrol et.") from exc
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        if type(exc) is ValueError:
            raise
        raise ValueError("Ollama geçerli bir JSON döndürmedi. Taslak korundu.") from exc
    finally:
        client.close()


def draft(notes, settings=None, ollama=None):
    """The original notes-only interface also accepts an optional structured brief."""
    brief = settings if settings is not None else {}
    if not isinstance(brief, dict):
        raise ValueError("Senaryo ayarları geçersiz.")
    notes = string(notes, "Kaynak notları", 5000, required=False)
    topic = string(brief.get("topic", ""), "Konu", 300, required=False)
    if not notes and not topic:
        raise ValueError("Konu veya kaynak notlarını yaz.")
    count = bounded(brief.get("count", 3), "count", 1, 24)
    language = string(brief.get("language", "Türkçe"), "language", 60)
    kinds = choices(brief.get("types", ["type", "globe", "quote", "date"]), STORY_TYPES)
    instructions = string(brief.get("system", "Kısa, doğal ve öğretici bir video senaryosu yaz."), "system", 3000)
    system = (f"{instructions}\nYanıt dili {language}. Tam {count} sahne yaz. Verilen kaynak notlarının dışına çıkma. "
              "Sayı veya kaynak uydurma. Her sahnede ayrı bir fikri anlat. baslik en fazla 78, metin en fazla 176, "
              "speech en fazla 380 karakter. speech doğal, seslendirilecek metin. "
              "Sadece şemaya uygun JSON ver. tip seçenekleri " + ", ".join(kinds))
    fields = dict(baslik=TEXT, tip={"type":"string", "enum": kinds}, metin=TEXT, speech=TEXT)
    if "code" in kinds:
        fields.update(code=TEXT, result=TEXT)
    if any(k in kinds for k in ("ring","compare")):
        fields.update(deger={"type":"number"}, ikinci={"type":"number"})
    schema = obj(title=TEXT, scenes={"type":"array", "items":obj(**fields), "minItems":count, "maxItems":count})
    raw = generate(ollama if ollama is not None else {}, system,
                   f"Konu\n{topic}\nKaynak notları\n{notes}", schema)
    plan = clean_plan(json.dumps(raw))
    if settings is not None:
        if len(plan["scenes"]) != count:
            raise ValueError("Model istenen sahne sayısını döndürmedi.")
        plan["title"] = string(raw.get("title"), "title", 64)
        for scene, item in zip(plan["scenes"], raw["scenes"]):
            if item.get("tip") not in kinds:
                raise ValueError("Model beklenmeyen bir sahne türü döndürdü.")
            scene["tip"] = item["tip"]
            scene["sure"] = bounded(brief.get("seconds", 6), "seconds", 1, 60, False)
            for field, limit in [("baslik",78),("metin",176),("speech",380)]:
                scene[field] = string(item.get(field), field, limit)
            if scene["tip"] in ("ring","compare"):
                for key in ("deger","ikinci"):
                    scene[key] = bounded(item.get(key), key, 0, 100, False)
    return plan


def model_parts(brief, ollama):
    """Accept only data. Never evaluate generated commands or scripts."""
    if not isinstance(brief, dict):
        raise ValueError("Model ayarları geçersiz.")
    prompt = string(brief.get("prompt"), "3D istemi", 3000)
    instructions = string(brief.get("system", "Design a coherent low-poly model from simple solids."), "system", 3000)
    shapes = choices(brief.get("shapes", list(SHAPES)), SHAPES)
    limit = bounded(brief.get("max_parts", 12), "max_parts", 1, 64)
    vector = {"type":"array", "items":{"type":"number"}, "minItems":3, "maxItems":3}
    part = obj(name=TEXT, shape={"type":"string", "enum":shapes}, size=vector, at=vector)
    schema = obj(parts={"type":"array","items":part,"minItems":1,"maxItems":limit})
    system = (instructions + "\nReturn JSON geometry only. Use at most " + str(limit) + " parts. "
              "Right-handed, Y up. size is full [width,height,depth] in positive units. "
              "at is center [x,y,z]. Bottom is y=0. Cylinder and cone axis is Y. "
              "Plan contact points carefully. No duplicate geometry. Short, distinct part names. "
              "Available shapes: " + ", ".join(shapes))
    raw = generate(ollama, system, prompt, schema)
    parts = raw.get("parts") if isinstance(raw,dict) else None
    if not isinstance(parts,list) or not 1 <= len(parts) <= limit:
        raise ValueError("Üretilen parça sayısı geçersiz.")
    clean = []
    for part in parts:
        if not isinstance(part,dict) or part.get("shape") not in shapes:
            raise ValueError("Üretilen şekil desteklenmiyor.")
        item = {"shape":part["shape"],"name":string(part.get("name"),"Parça adı",40)}
        for key in ("size","at"):
            vec = part.get(key)
            if not isinstance(vec,list) or len(vec)!=3:
                raise ValueError(f"{key} için üç koordinat gerekli.")
            item[key] = [bounded(x,key,.0001 if key=="size" else -10000,10000,False) for x in vec]
        clean.append(item)
    return {"parts":clean}


def request(data):
    if not isinstance(data, dict):
        raise ValueError("Yapılandırma geçersiz.")
    options = data.get("ollama",{})
    brief = data.get("brief")
    if data.get("task") == "model":
        return model_parts(brief,options)
    if data.get("task") == "script" and isinstance(brief,dict):
        return draft(brief.get("notes",""),brief,options)
    raise ValueError("Görev script veya model olmalı.")


if __name__ == "__main__":
    try:
        result = request(json.load(sys.stdin.buffer))
        sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False).encode("utf-8"))
    except (ValueError, KeyError, TypeError) as error:
        print(str(error),file=sys.stderr)
        sys.exit(1)
