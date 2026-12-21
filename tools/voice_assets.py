"""Generate offline Turkish and Polish WAV voiceovers with stock eSpeak NG."""
from __future__ import annotations

import argparse
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

LANGUAGES = ("tr", "pl")
MAX_LENGTH = 380


def available() -> bool:
    """Check for the external executable without loading a model or starting playback."""
    return shutil.which("espeak-ng") is not None


def synthesize(text: str, lang: str = "tr", speed: int = 150) -> bytes:
    """Return one mono, 16-bit PCM WAV. Only the two stock voices are permitted."""
    if lang not in LANGUAGES:
        raise ValueError("Ses dili tr veya pl olmalı.")
    if type(speed) is not int or not 100 <= speed <= 220:
        raise ValueError("Hız 100–220 arasında bir tam sayı olmalı.")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_LENGTH:
        raise ValueError(f"Seslendirme metni 1–{MAX_LENGTH} karakter olmalı.")
    text = " ".join(text.split())
    if not text.isprintable():
        raise ValueError("Seslendirme metninde geçersiz kontrol karakteri var.")
    engine = shutil.which("espeak-ng")
    if not engine:
        raise RuntimeError("eSpeak NG bulunamadı. Kurulumu docs/voices.md dosyasından kontrol et.")

    # Use a real WAV file so the header encodes the exact frame count.
    with tempfile.TemporaryDirectory(prefix="sahne-voice-") as tmp:
        target = Path(tmp) / "voice.wav"
        try:
            subprocess.run(
                [engine, "-v", lang, "-s", str(speed), "-b", "1",
                 "--stdin", "-w", str(target)],
                input=text.encode("utf-8"), stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, timeout=30, check=True,
            )
            data = target.read_bytes()
            with wave.open(io.BytesIO(data), "rb") as wav:
                if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or not wav.getnframes():
                    raise ValueError("Ses motoru geçerli mono PCM üretmedi.")
                if wav.getnframes() > 59.7 * wav.getframerate():
                    raise ValueError("Ses 59,7 saniyeyi aştı. Metni iki sahneye böl.")
        except (OSError, EOFError, wave.Error, subprocess.SubprocessError) as err:
            raise RuntimeError("eSpeak NG ses üretemedi. Kurulumu ve dil dosyalarını kontrol et.") from err
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Türkçe veya Lehçe WAV seslendirme oluştur.")
    parser.add_argument("output", type=Path, help="Oluşturulacak yeni WAV dosyası")
    parser.add_argument("--lang", choices=LANGUAGES, default="tr")
    parser.add_argument("--speed", type=int, default=150, help="Dakikadaki sözcük sayısı")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="Kısa seslendirme metni")
    source.add_argument("--input", type=Path, help="UTF-8 metin dosyası")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".wav":
        parser.error("Çıktı dosyası .wav uzantılı olmalı.")
    try:
        text = args.input.read_text(encoding="utf-8-sig") if args.input else args.text
        audio = synthesize(text, args.lang, args.speed)
        with args.output.open("xb") as out:
            out.write(audio)
    except FileExistsError:
        parser.error("Bu dosya zaten var. Başka bir ad seç.")
    except (ValueError, RuntimeError, OSError) as exc:
        parser.error(str(exc))
    print(args.output)


if __name__ == "__main__":
    main()
