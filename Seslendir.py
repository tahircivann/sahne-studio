"""First-run bootstrap. Install the renderer in an isolated folder next to this file."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def start():
    os.chdir(ROOT)
    if sys.version_info<(3,10):
        sys.exit("Python 3.10 veya üzerini kur. Python 3.12 önerilir.")
    env = ROOT/".deps"/"voicebox-venv"
    exe = env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    if not exe.exists():
        print("Sahne için yerel Python ortamı hazırlanıyor…",flush=True)
        subprocess.run([sys.executable,"-m","venv",str(env)],check=True)
    python = [str(exe),"-X","utf8"]
    probe = "import numpy, yaml, PIL, moderngl, imageio_ffmpeg"
    if subprocess.run(python+["-c",probe],stderr=subprocess.DEVNULL).returncode:
        print("İlk kurulum • Python paketleri ve FFmpeg indiriliyor…",flush=True)
        subprocess.run(python+["-m","pip","install","--only-binary=:all:","-r",
                              "tools/lesson/requirements.txt"],check=True)
    return subprocess.call(python+["-m","tools.lesson.personal"])


if __name__=="__main__":
    try:
        sys.exit(start())
    except (OSError,subprocess.CalledProcessError) as exc:
        sys.exit(f"Kurulum tamamlanamadı. Python, venv ve bağlantıyı kontrol et. {exc}")
