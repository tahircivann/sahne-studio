"""Run from the repository root with python -m tools.lesson."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import yaml

from . import coding, load
from .audio import mix, plan, music_copy, ffmpeg
from .export import handoff, proofs
from .geometry import obj_text


def preset_name(spec):
    if isinstance(spec,str):
        return spec
    target = spec.get("target")
    return spec["preset"]+(f" ({target})" if isinstance(target,str) else "")


def main():
    parser = argparse.ArgumentParser(description="Yerel 3D ders ve kodlama videosu üretimi")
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
    # A coding episode (kind: kod) has no 3D model. Timing, voice and export are shared.
    code = coding.is_coding(args.recipe)
    if code and args.recording:
        parser.error("--recording kodlama videolarında henüz kullanılamaz")
    doc,parts,anchors = (coding.load(args.recipe),None,None) if code else load(args.recipe)
    if args.voicebox is not None:
        if args.mode or not args.voicebox.strip():
            parser.error("--voicebox tek başına bir profil adı alır")
        doc["audio"]["mode"]="voicebox"
        doc["audio"].setdefault("voicebox",{})["profile"]=args.voicebox
    if args.mode:
        doc["audio"]["mode"] = args.mode
    if args.height:
        doc["render"]["height"] = args.height
    if code:
        print(f'{len(doc["shots"])} sahne • kodlama • {len(doc["grids"])} grid • {len(doc["code"])} kod',flush=True)
    else:
        stages = {tuple(sorted(s["show"])) for s in doc["shots"]}
        print(f'{len(doc["shots"])} sahne • {len(parts)} öğe • {len(stages)} görünüm',flush=True)
    for key,(count,digest) in sorted(doc["catalog"].items()):
        print(f"Katalog • {key} • {count}× • {digest}")
    for warning in doc["warnings"]:
        print("Uyarı •",warning,flush=True)
    if args.check and code:
        print("\n".join(coding.describe(doc)))
        print("YAML ve kod sahneleri doğrulandı.")
        return
    if args.check:
        for stage in stages:
            obj_text(parts,stage)
        for shot in doc["shots"]:
            if "preset" in shot:
                # The numbers a named camera resolved to, to copy into bolum.yaml for fine tuning.
                cams = "  ".join("["+", ".join(f"{x:g}" for x in cam)+"]" for cam in shot["camera"])
                print(f'Kamera • {shot["id"]} • {preset_name(shot["preset"])} → {cams}')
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
    if code:
        coding.handoff(doc,out)
    else:
        handoff(doc,parts,out)
    if args.assets:
        return
    from .render import Design, movie, WEB
    design = coding.Design(doc) if code else Design(doc,parts,anchors)
    (coding.proofs if code else proofs)(design,out)
    if not args.preview:
        if args.recording:
            encode(out)
        else:
            mix(doc,out,WEB)
        movie(design,out)
        from .publish import write_page
        publication = write_page(doc, args.recipe.parent, out)
        if publication.get("shorts"):
            from .shorts import build as shorts, finish, prepare
            shorts(doc, out, prepare(doc, publication))
            finish(out, publication)
        from .film import build as film_project
        film_project(out)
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
