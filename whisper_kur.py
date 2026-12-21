"""Install the optional offline caption engine and verify the multilingual Tiny model."""
import hashlib
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent
FILES = {
    "config.json": "a73a28cdfe1c43ccc7202fa333d1f89c202477271407ae9a7f19afa52039cac8",
    "model.bin": "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1",
    "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
    "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
}


def install():
    subprocess.run([sys.executable, "-m", "pip", "install", "--target",
                    str(ROOT/".deps"/"whisperlib"), "faster-whisper==1.2.1"], check=True)
    target = ROOT/"voices"/"whisper"
    target.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        dest = target / name
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == digest:
            continue
        temp = target / (name + ".part")
        urllib.request.urlretrieve("https://huggingface.co/Systran/faster-whisper-tiny/resolve/main/" + name, temp)
        if hashlib.sha256(temp.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{name} doğrulanamadı. Model sürümünü kontrol et.")
        temp.replace(dest)
    print("Whisper hazır. Sahne’yi yeniden başlat.")


if __name__ == "__main__":
    install()
