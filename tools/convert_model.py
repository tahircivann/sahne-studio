"""Convert trusted local meshes with Blender 4.3+ to Sahne's grouped Y-up OBJ."""
import argparse
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

FORMATS = {".glb", ".gltf", ".fbx", ".stl", ".obj"}


def convert(source, dest):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    suffix = source.suffix.lower()
    path = str(source)
    if suffix in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif suffix == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path, use_image_search=False, use_anim=False)
    elif suffix == ".stl":
        bpy.ops.wm.stl_import(filepath=path)
    elif suffix == ".obj":
        bpy.ops.wm.obj_import(filepath=path, use_split_objects=True, use_split_groups=True)
    else:
        raise ValueError("Dosya türü desteklenmiyor.")
    bpy.context.view_layer.update()
    lines = ["# Sahne Studio • +Y yukarı"]
    parts = vertices = triangles = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.data.polygons:
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        parts += 1
        triangles += len(mesh.loop_triangles)
        if parts > 64 or triangles > 45000 or vertices + len(mesh.vertices) > 135000:
            raise ValueError("Sınır 64 parça ve 45.000 üçgen. Modeli sadeleştir.")
        clean = " ".join(obj.name.replace("#", "").split())[:40]
        lines.append("o " + (clean or f"Parça {parts}"))
        for v in mesh.vertices:
            x, y, z = obj.matrix_world @ v.co
            if not all(math.isfinite(n) and abs(n) < 1e10 for n in (x,y,z)):
                raise ValueError("Model koordinatı geçersiz.")
            lines.append(f"v {x:.8g} {z:.8g} {-y:.8g}")
        flip = obj.matrix_world.to_3x3().determinant() < 0
        for tri in mesh.loop_triangles:
            ids = list(tri.vertices)
            if flip:
                ids.reverse()
            lines.append("f " + " ".join(str(vertices + i + 1) for i in ids))
        vertices += len(mesh.vertices)
    result = "\n".join(lines)+"\n"
    if not triangles or len(result.encode()) > 3000000:
        raise ValueError("Üçgen bulunamadı veya OBJ çıktısı 3 MB sınırını aştı.")
    with dest.open("x", encoding="utf-8", newline="\n") as out:
        out.write(result)
    print(f"{dest.name} • {parts} parça, {triangles} üçgen")


def main():
    inside = "bpy" in sys.modules
    cli = argparse.ArgumentParser(description="Güvendiğin bir modeli Sahne için OBJ biçimine çevir.")
    cli.add_argument("source", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if inside else None)
    src = args.source.resolve()
    if not src.is_file() or src.suffix.lower() not in FORMATS:
        cli.error("GLB, glTF, STL, FBX veya OBJ dosyası seç.")
    dest = (args.out or src.with_name(src.stem+"-sahne.obj")).resolve()
    if dest.exists() or dest.suffix.lower() != ".obj":
        cli.error("Çıktı için kullanılmayan bir .obj dosya adı seç.")
    if inside:
        convert(src,dest)
        return
    exe = shutil.which(os.environ.get("BLENDER_BIN","blender"))
    if not exe:
        cli.error("Blender 4.3+ kurup PATH veya BLENDER_BIN ayarla. https://www.blender.org/download/")
    cmd = [exe, "--background", "--factory-startup", "--disable-autoexec", "--threads", "2",
           "--python-exit-code","1","--python",str(Path(__file__).resolve()),"--",str(src),"--out",str(dest)]
    subprocess.run(cmd, check=True, timeout=180)


if __name__ == "__main__":
    main()
