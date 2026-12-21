"""Generate the three-leg table in Blender and export a self-contained Sahne project."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

BEATS = [
    dict(baslik="Tablanın altına bak", etiket="01  /  PARÇALAR",
         metin="Yuvarlak tabla yukarı kalkınca taşıyıcı diskteki üç pimi görebilirsin.",
         hareket="explode", aci=-62, donus=52, egim=22, sure=5),
    dict(baslik="Pimleri hizala", etiket="02  /  BİRLEŞTİRME",
         metin="Üç yuvayı pimlerle aynı eksene getir. Tabla, diske paralel olarak iner.",
         hareket="assemble", aci=-10, donus=33, egim=8, sure=5),
    dict(baslik="Teması incele", etiket="03  /  KONTROL",
         metin="Tablanın diske oturduğunu ve üç ayağın aynı düzleme bastığını kontrol et.",
         hareket="turn", aci=23, donus=83, egim=17, sure=4),
]
FPS = 30
GAP = 90
ZOOM = 109


def build(dest, preview):
    import bpy
    from mathutils import Vector

    dest.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False  # Works on builds without OpenImageDenoise.
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = FPS * sum(b["sure"] for b in BEATS)
    scene.render.filepath = "//frames/"
    scene.render.image_settings.file_format = "PNG"
    scene.world = bpy.data.worlds.new("Stüdyo")
    scene.world.color = (.08, .11, .16)

    def material(name, color, roughness=.35, metal=0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.diffuse_color = (*color, 1)
        shader = m.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = m.diffuse_color
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metal
        return m

    teal = material("Adaçayı", (.025, .48, .43))
    blue = material("Lacivert", (.017, .056, .103))
    gold = material("Pirinç", (.85, .45, .118), .25, .75)
    wood = material("Kayın", (.58, .303, .132), .42)
    rubber = material("Kauçuk", (.018, .022, .027), .65)
    parts = []

    def turned(name, profile, mat, center=(0, 0), leaning=(0, 0), steps=16):
        # Horizontal rings keep the splayed legs flat against the floor and disc.
        verts, faces = [], []
        for j, (z, radius) in enumerate(profile):
            for i in range(steps):
                angle = math.tau * i / steps
                verts.append((center[0]+leaning[0]*z+radius*math.cos(angle),
                              center[1]+leaning[1]*z+radius*math.sin(angle), z))
                if j:
                    a = (j-1)*steps+i
                    b = (j-1)*steps+(i+1) % steps
                    faces.append((a, b, b+steps, a+steps))
        faces += [tuple(reversed(range(steps))), tuple(range(len(verts)-steps, len(verts)))]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        for face in mesh.polygons[:-2]:
            face.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        mesh.materials.append(mat)
        return obj

    board = turned("Tabla", [(.415, .213), (.418, .218), (.423, .22),
                             (.448, .22), (.452, .218), (.454, .214)], teal, steps=48)
    parts.append(board)
    parts.append(turned("Taşıyıcı disk", [(.377, .157), (.384, .163),
                                          (.411, .163), (.415, .16)], blue, steps=36))
    for j in range(3):
        angle = j * math.tau / 3 + math.pi/2
        radial = (math.cos(angle), math.sin(angle))
        center = tuple(.102 * v for v in radial)
        # 0.5 mm radial clearance and 1 mm end clearance for the blind bores.
        cut = turned("Yuva", [(.409, .0095), (.436, .0095)], teal, center)
        op = board.modifiers.new("Yuva", "BOOLEAN")
        op.operation, op.solver, op.object = "DIFFERENCE", "EXACT", cut
        bpy.context.view_layer.objects.active = board
        bpy.ops.object.modifier_apply(modifier=op.name)
        bpy.data.objects.remove(cut, do_unlink=True)
        parts.append(turned(f"Pim {j+1}", [(.415, .009), (.433, .009), (.435, .007)],
                            gold, center))
        foot = tuple(.185*v for v in radial)
        slope = tuple(-.069*v/.377 for v in radial)
        parts.append(turned(f"Ayak {j+1}", [(.038, .017), (.355, .028),
                                            (.374, .028), (.377, .026)], wood, foot, slope))
        parts.append(turned(f"Bilezik {j+1}", [(.005, .016), (.007, .017),
                                               (.038, .017)], gold, foot, slope))
        parts.append(turned(f"Taban {j+1}", [(0, .014), (.005, .014)], rubber, foot, slope))

    # Bake world-space coordinates, converting Z-up to the studio's Y-up convention.
    # Split the concave board faces with Blender's tessellator to retain all bores.
    vertices = []
    lines = ["# Sahne Studio • mini sehpa • +Y yukarı • mm"]
    for part in parts:
        mesh = part.data
        lines.append("o " + part.name)
        first = 1 + len(vertices)
        for vert in mesh.vertices:
            co = part.matrix_world @ vert.co
            vertices.append(co)
            lines.append("v " + " ".join(f"{n*1000:.2f}" for n in (co.x, co.z, -co.y)))
        mesh.calc_loop_triangles()
        for face in mesh.loop_triangles:
            lines.append("f " + " ".join(str(first+i) for i in face.vertices))
    obj = "\n".join(lines)+"\n"
    (dest/"Sehpa.obj").write_text(obj, encoding="utf-8")
    project = dict(version=1, title="Mini sehpa", brand="ATÖLYE", ratio="land",
                   color="deniz", fade=False, volume=28, music="tema", captions=True,
                   scenes=[dict(**beat, tip="model", obj=obj, yakin=ZOOM, ayrim=GAP,
                                eksen="up", parca=0, rehber=beat["hareket"]!="turn",
                                kaynak="Blender  •  Temsili montaj, sabitleme ayrıntıları gösterilmedi.")
                           for beat in BEATS])
    (dest/"blender.sahne").write_text(json.dumps(project, ensure_ascii=False), encoding="utf-8")

    # Mirror the web engine's bounding-box normalization and orthographic orbit.
    lo = Vector([min(v[i] for v in vertices) for i in range(3)])
    hi = Vector([max(v[i] for v in vertices) for i in range(3)])
    target, scale = (lo+hi)/2, (hi-lo).length/2.7
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.name = "Yörünge"
    camera.data.type = "ORTHO"
    camera.data.clip_start = .01
    start = 1
    for beat in BEATS:
        count = beat["sure"]*FPS
        scene.timeline_markers.new(beat["baslik"], frame=start)
        for frame in range(start, start+count):
            u = (frame-start)/count
            t = max(0, min(1, (u-.12)/.74))
            smooth = t*t*(3-2*t)
            separation = {"explode":smooth, "assemble":1-smooth, "turn":0}[beat["hareket"]]*GAP/100
            board.location.z = scale*.77*separation
            board.keyframe_insert(data_path="location", index=2, frame=frame)
            yaw = math.radians(beat["aci"]+u*beat["donus"])
            pitch = math.radians(beat["egim"])
            c = math.cos(pitch)
            camera.location = target+Vector((-math.sin(yaw)*c, -math.cos(yaw)*c, math.sin(pitch)))*4.5
            camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
            camera.data.ortho_scale = 2*scale*(1.54+.82*separation)*100/ZOOM
            camera.keyframe_insert(data_path="location", frame=frame)
            camera.keyframe_insert(data_path="rotation_euler", frame=frame)
            camera.data.keyframe_insert(data_path="ortho_scale", frame=frame)
        start += count

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.0001))
    bpy.context.object.name = "Zemin"
    bpy.context.object.data.materials.append(material("Koyu mavi", (.023,.038,.06), .65))
    for name, pos, color, power, size in [
        ("Ana", (-.65,-.67,1.3), (1,.89,.76), 36, 1),
        ("Dolgu", (.9,-.3,.55), (.67,.86,1), 18, .8),
        ("Kontur", (.18,.64,1.06), (1,.93,.87), 45, .55)
    ]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        lamp = bpy.context.object
        lamp.name = name
        lamp.data.color, lamp.data.energy, lamp.data.size = color, power, size
        lamp.rotation_euler = (target-lamp.location).to_track_quat("-Z","Y").to_euler()

    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/"Sehpa.blend"))
    if preview:
        scene.frame_set(151)
        scene.render.filepath = str(dest/"onizleme.png")
        bpy.ops.render.render(write_still=True)


def main():
    inside = "bpy" in sys.modules
    args = sys.argv[sys.argv.index("--")+1:] if inside else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Mini sehpa modelini ve sahne planını üret.")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1]/"output"/"blender")
    parser.add_argument("--preview", action="store_true", help="151. kareyi PNG olarak da üret.")
    options = parser.parse_args(args)
    if inside:
        build(options.out.resolve(), options.preview)
        return
    executable = shutil.which(os.environ.get("BLENDER_BIN", "blender"))
    if not executable:
        parser.error("Blender bulunamadı. https://www.blender.org/download/ adresinden yükleyip "
                     "PATH'e ekle veya BLENDER_BIN değişkenine çalıştırılabilir dosyanın yolunu yaz.")
    command = [executable, "--background", "--factory-startup", "--threads", "2",
               "--python-exit-code", "1", "--python", str(Path(__file__).resolve()), "--", *args]
    subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
