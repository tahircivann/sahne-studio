"""Loopback-only Voicebox client. No remote URLs, profile uploads or default voices."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import unicodedata
import wave

from .audio import RATE, ffmpeg, read_pcm, wav_bytes


def normalize(value):
    return unicodedata.normalize("NFC", value.strip()).casefold()


def settings(data):
    if not isinstance(data, dict) or set(data)-{"profile","port","timeout","seed"}:
        raise ValueError("Voicebox ayarlarında profile, port, timeout ve seed kullanılabilir.")
    opts = {"port":17493, "timeout":900, "seed":42, **data}
    if not isinstance(opts.get("profile"),str) or not 1<=len(opts["profile"].strip())<=100:
        raise ValueError("Voicebox için tam profil adını yaz.")
    for key,lo,hi in [("port",1,65535),("timeout",10,3600),("seed",0,2147483647)]:
        if type(opts[key]) is not int or not lo<=opts[key]<=hi:
            raise ValueError(f"Voicebox {key} değeri {lo}–{hi} aralığında olmalı.")
    return opts


class Voicebox:
    def __init__(self, data, cache, language="tr"):
        self.config = settings(data)
        self.cache = Path(cache)
        self.language = language
        if language not in {"tr", "pl"}:
            raise ValueError("Voicebox için tr veya pl seç.")
        profiles = self.request("/profiles")
        if not isinstance(profiles,list):
            raise ValueError("Voicebox /profiles yanıtı geçersiz.")
        name = normalize(self.config["profile"])
        matches = [p for p in profiles if isinstance(p,dict) and isinstance(p.get("name"),str)
                   and normalize(p["name"])==name]
        if len(matches)!=1:
            raise ValueError("Bu isimle tek bir Voicebox profili bulunmalı. Profil adını kontrol et.")
        profile = matches[0]
        if profile.get("voice_type","cloned")!="cloned" or profile.get("sample_count")==0:
            raise ValueError("Ses örneği bulunan bir Voicebox klon profili seç.")
        self.profile_id = profile.get("id")
        if not isinstance(self.profile_id,str) or not self.profile_id:
            raise ValueError("Profil kimliği eksik.")
        self.revision = profile.get("updated_at")
        self.name = profile["name"]

    def request(self, path, data=None, audio=False):
        # Do not follow redirects or honor system proxies for private audio.
        con = http.client.HTTPConnection("127.0.0.1",self.config["port"],
                                         timeout=self.config["timeout"] if data else 30)
        try:
            body = json.dumps(data,ensure_ascii=False).encode() if data else None
            con.request("POST" if data else "GET",path,body,
                        {"Content-Type":"application/json"} if data else {})
            response = con.getresponse()
            if response.status==409:
                raise RuntimeError("Voicebox → Models içinden Chatterbox Multilingual modelini indir.")
            if response.status not in (200,201,202):
                raise RuntimeError(f"Voicebox HTTP {response.status} • {path.split('/')[1]}. "
                                   "Yerel API, Chatterbox Multilingual ve Voicebox sürümünü kontrol et.")
            limit = 16000000 if audio else 4000000
            raw = response.read(limit+1)
            if not raw or len(raw)>limit:
                raise ValueError("Voicebox yanıt boyutu geçersiz.")
            if audio:
                return raw
            return json.loads(raw)
        except (OSError,http.client.HTTPException) as exc:
            raise RuntimeError(f"Voicebox'a ulaşılamadı. Uygulamayı aç ve yerel API portunu "
                               f"kontrol et ({self.config['port']}).") from exc
        finally:
            con.close()

    def generate(self,payload):
        deadline = time.monotonic()+self.config["timeout"]
        row = self.request("/generate",payload)
        job = row.get("id") if isinstance(row,dict) else None
        if not isinstance(job,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}",job):
            raise ValueError("Voicebox üretim kimliği geçersiz.")
        while True:
            if (not isinstance(row,dict) or row.get("id")!=job or row.get("profile_id")!=self.profile_id
                    or row.get("language")!=self.language or row.get("engine")!=payload["engine"]):
                raise ValueError("Ses profili, motor, dil veya iş kimliği eşleşmedi. Üretim durdu.")
            status = row.get("status")
            if status=="completed":
                return self.request("/audio/"+job,audio=True)
            if status not in {"queued","pending","loading_model","generating","processing"}:
                raise RuntimeError("Voicebox üretimi başarısız. Uygulamada geçmişi ve modeli kontrol et.")
            if time.monotonic()>=deadline:
                raise RuntimeError("Voicebox zaman aşımı. Uygulamada son işin durumuna bak.")
            time.sleep(1)
            row = self.request("/history/"+job)

    def clip(self,spoken):
        payload = dict(profile_id=self.profile_id,language=self.language,engine="chatterbox",
                       text=spoken,seed=self.config["seed"],require_downloaded=True,personality=False)
        identity = json.dumps([self.revision,payload],sort_keys=True).encode()
        key = hashlib.sha256(identity).hexdigest()
        self.cache.mkdir(mode=0o700,parents=True,exist_ok=True)
        path = self.cache/(key+".wav")
        if path.exists():
            return read_pcm(path.read_bytes())
        raw = self.generate(payload)
        if not raw.startswith((b"RIFF",b"fLaC",b"OggS",b"ID3",b"\xff\xfb")):
            raise ValueError("Voicebox ses dosyası döndürmedi.")
        try:
            pcm = read_pcm(raw)
        except (wave.Error,EOFError,ValueError):
            # Voicebox installations may store stereo, float WAV or FLAC audio.
            decoded = subprocess.run(
                [ffmpeg(),"-v","error","-nostdin","-protocol_whitelist","pipe","-i","pipe:0",
                 "-t","60","-ar",str(RATE),"-ac","1","-c:a","pcm_s16le","-f","wav","pipe:1"],
                input=raw,capture_output=True,check=True,timeout=60)
            import numpy as np
            import io
            with wave.open(io.BytesIO(decoded.stdout),"rb") as src:
                pcm = np.frombuffer(src.readframes(60*RATE),dtype="<i2")/32768.
        if not .25*RATE<=len(pcm)<min(40,5+len(spoken)/4)*RATE or abs(pcm).max()<.004:
            raise ValueError("Ses çok kısa, uzun veya sessiz. Voicebox önizlemesini kontrol et.")
        # Atomic per-line writes make an interrupted run resumable.
        with tempfile.NamedTemporaryFile(dir=self.cache,delete=False) as f:
            f.write(wav_bytes(pcm))
        os.replace(f.name,path)
        return read_pcm(path.read_bytes())
