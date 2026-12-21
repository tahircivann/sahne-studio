"""Optional local assistants. Never fall back to a hosted model."""
import http.client
import io
import importlib.util
import json
import os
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


def draft(notes):
    if not isinstance(notes, str) or not 1 <= len(notes.strip()) <= 5000:
        raise ValueError("Konu veya notlarını yaz (en çok 5000 karakter).")
    instruction = ('Türkçe kısa eğitim videosu için 3-6 sahnelik senaryo taslağı üret. '
                   'Sadece verilen notlara dayan. Kaynak veya sayı uydurma. Sadece JSON döndür. '
                   'tip alanı type, globe, date, code veya quote. Her sure 3-30 saniye. '
                   'Örnek şema {"title":"Başlık","scenes":[{"tip":"type","baslik":"Kısa başlık",'
                   '"metin":"Ekran yazısı","speech":"Anlatım","sure":6}]}.')
    body = json.dumps(dict(model=os.environ.get("SAHNE_MODEL", "qwen2.5:3b"),
                           system=instruction, prompt=notes, stream=False, format="json",
                           options=dict(temperature=.3, num_predict=2400)))
    client = http.client.HTTPConnection("127.0.0.1",11434,timeout=180)
    try:
        client.request("POST","/api/generate",body,{"Content-Type":"application/json"})
        response = client.getresponse()
        if response.status != 200:
            raise ValueError("Ollama modeli bulunamadı. SAHNE_MODEL ayarını kontrol et.")
        return clean_plan(json.loads(response.read(256000))["response"])
    except (OSError, http.client.HTTPException) as exc:
        raise ValueError("Yerel Ollama yanıt vermedi. Modeli indir ve ollama serve ile başlat.") from exc
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ValueError("Modelin JSON yanıtı okunamadı. Notların korundu.") from exc
    finally:
        client.close()
