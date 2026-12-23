"""Run from the repository root with python -m tools.lesson."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import yaml

from . import load
from .audio import mix, plan, music_copy, ffmpeg
from .export import handoff, proofs
from .geometry import obj_text


def main():
    parser = argparse.ArgumentParser(description="Yerel 3D ders üretimi")
    parser.add_argument("recipe",type=Path)
    parser.add_argument("--out",type=Path,help="Yeni çıktı klasörü")
    parser.add_argument("--mode",choices=["espeak","silent","takes"])
    parser.add_argument("--voicebox",metavar="PROFİL",help="Bu bölümde yerel Voicebox profilini kullan")
    parser.add_argument("--recording", type=Path, help="Yerel video veya ses dosyasının sesini kullan")
    parser.add_argument("--timing", type=Path, help="Sahne ve altyazı zamanlarını içeren YAML")
    parser.add_argument("--studio", action="store_true", help="Bitmiş MP4 ile açılan yerel Studio üret")
    parser.add_argument("--dub",action="store_true",help="Anlatımsız bir kopya da üret")
    parser.add_argument("--height",type=int,choices=[720,1080])
    task = parser.add_mutually_exclusive_group()
    task.add_argument("--check",action="store_true",help="YAML ve geometriyi dosya yazmadan denetle")
    task.add_argument("--preview",action="store_true",help="Sahne planı, kapak, sesler ve proje üret")
    task.add_argument("--assets",action="store_true",help="GL ve FFmpeg olmadan yalnızca proje ve kaynaklar")
    args = parser.parse_args()
    if bool(args.recording) != bool(args.timing):
        parser.error("--recording ve --timing birlikte kullanılmalı")
    if args.recording and (args.mode or args.voicebox is not None or args.dub or args.check):
        parser.error("--recording ile --mode, --voicebox, --dub veya --check kullanılamaz")
    if args.studio and (args.check or args.preview or args.assets):
        parser.error("--studio için tam video üretimi gerekli")
    if args.dub and (args.preview or args.check or args.assets):
        parser.error("--dub için tam video üretimi gerekli")
    doc,parts,anchors = load(args.recipe)
    if args.voicebox is not None:
        if args.mode or not args.voicebox.strip():
            parser.error("--voicebox tek başına bir profil adı alır")
        doc["audio"]["mode"]="voicebox"
        doc["audio"].setdefault("voicebox",{})["profile"]=args.voicebox
    if args.mode:
        doc["audio"]["mode"] = args.mode
    if args.height:
        doc["render"]["height"] = args.height
    stages = {tuple(sorted(s["show"])) for s in doc["shots"]}
    print(f'{len(doc["shots"])} sahne • {len(parts)} öğe • {len(stages)} görünüm',flush=True)
    if args.check:
        for stage in stages:
            obj_text(parts,stage)
        print("YAML ve OBJ doğrulandı.")
        return
    if args.out is None:
        parser.error("--out ile yeni bir klasör seç")
    if args.out.exists():
        parser.error("Çıktı klasörü var. Yeni bir ad gir.")
    if not args.assets and not args.preview:
        ffmpeg()
    if not args.recording and doc["audio"]["mode"]=="espeak" and not shutil.which("espeak-ng"):
        parser.error("eSpeak NG kur veya --mode silent seç")
    out = args.out
    out.mkdir(parents=True)
    if args.recording:
        from .recording import plan_recording, encode
        plan_recording(doc, args.recording, args.timing, out)
    else:
        plan(doc,args.recipe.resolve().parent,out)
    print(f'{doc["frames"]} kare • {doc["frames"]/doc["render"]["fps"]:.2f} sn',flush=True)
    handoff(doc,parts,out)
    if args.assets:
        return
    from .render import Design, movie, WEB
    design = Design(doc,parts,anchors)
    proofs(design,out)
    if not args.preview:
        if args.recording:
            encode(out)
        else:
            mix(doc,out,WEB)
        movie(design,out)
        from .publish import write_page
        publication = write_page(doc, args.recipe.parent, out)
        if args.studio:
            from .personal import private_studio
            private_studio(out, None, publication)
        if args.dub:
            music_copy(doc,out,WEB)
    print("Hazır •",out)


if __name__=="__main__":
    try:
        main()
    except (subprocess.CalledProcessError,ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,yaml.YAMLError) as exc:
        sys.exit(f"Üretim durdu • {exc}")
