"""Runs inside Blender. Small modelling kit and frame loop for kind: sinema episodes.

blender -b --factory-startup -P tools/lesson/sinema_kit.py -- is.json
is.json (written by sinema.py) names the scene file, frame folder, shots and cue times.
Each scene function receives a Scene and returns update(sec), called before every frame.
"""
import importlib.util
import json
import math
from pathlib import Path
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

FONT = Path(__file__).resolve().parents[2]/"web"/"manrope-800.ttf"
TEAL, WARM, PINK, GOLD = "#48e4d2", "#ff7853", "#ff6fa3", "#ffc46b"


def rgb(value):
    """#rrggbb to the linear colour Blender expects."""
    parts = [int(value[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in parts)


def ease(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)


def pop(x):
    """0 to 1 with a small overshoot, for things that appear."""
    x = min(1, max(0, x))
    return 1+2.7*(x-1)**3+1.7*(x-1)**2


def track(sec, keys):
    """Smooth value between (time, value) keys. Values are numbers or tuples."""
    if sec <= keys[0][0]:
        return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if sec <= b:
            x = ease((sec-a)/max(1e-6, b-a))
            return tuple(p+(q-p)*x for p, q in zip(u, v)) if isinstance(u, tuple) else u+(v-u)*x
    return keys[-1][1]


class Shape:
    """Joins primitives into one mesh, so that repeated objects can share it."""
    def __init__(self):
        self.bm, self.mats = bmesh.new(), []

    def add(self, kind, mat, at=(0, 0, 0), size=(1, 1, 1), rot=(0, 0, 0), seg=24, smooth=True, bevel=0., taper=1.):
        b = bmesh.new()
        if kind == "ball":
            bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(6, seg//2), radius=.5)
        elif kind == "ico":
            bmesh.ops.create_icosphere(b, subdivisions=seg if seg < 6 else 2, radius=.5)
        elif kind == "box":
            bmesh.ops.create_cube(b, size=1)
        elif kind == "cyl":
            bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=.5, radius2=.5*taper, depth=1)
        elif kind == "ring":
            # size x is the diameter, y the tube thickness
            big, tube, n, m = size[0]/2, size[1]/2, seg*2, 10
            rows = [[b.verts.new(((big+tube*math.cos(v))*math.cos(u), (big+tube*math.cos(v))*math.sin(u), tube*math.sin(v)))
                     for v in (math.tau*j/m for j in range(m))] for u in (math.tau*i/n for i in range(n))]
            for i in range(n):
                for j in range(m):
                    b.faces.new([rows[i][j], rows[(i+1) % n][j], rows[(i+1) % n][(j+1) % m], rows[i][(j+1) % m]])
        elif kind == "heart":
            pts = [(16*math.sin(a)**3/34, (13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))/34)
                   for a in (math.tau*i/40 for i in range(40))]
            front = [b.verts.new((x*.8, -.14, z*.8)) for x, z in pts]
            mid = [b.verts.new((x, 0, z)) for x, z in pts]
            back = [b.verts.new((x*.8, .14, z*.8)) for x, z in pts]
            for i in range(40):
                j = (i+1) % 40
                b.faces.new([front[i], front[j], mid[j], mid[i]])
                b.faces.new([mid[i], mid[j], back[j], back[i]])
            b.faces.new(front[::-1])
            b.faces.new(back)
        if kind != "ring":
            bmesh.ops.scale(b, vec=size, verts=b.verts)
        if bevel:
            bmesh.ops.bevel(b, geom=list(b.edges), offset=bevel, segments=3, affect="EDGES", profile=.5)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        bmesh.ops.transform(b, matrix=Matrix.Translation(at) @ Euler(rot).to_matrix().to_4x4(), verts=b.verts)
        if mat not in self.mats:
            self.mats.append(mat)
        for f in b.faces:
            f.material_index, f.smooth = self.mats.index(mat), smooth
        tmp = bpy.data.meshes.new("tmp")
        b.to_mesh(tmp)
        b.free()
        self.bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        return self

    def mesh(self, name="sekil"):
        out = bpy.data.meshes.new(name)
        self.bm.to_mesh(out)
        self.bm.free()
        for m in self.mats:
            out.materials.append(m)
        return out


class Scene:
    def __init__(self, shot, fps):
        self.id, self.cues, self.frames, self.fps = shot["id"], shot["cues"], shot["frames"], fps
        self.length = self.frames/fps
        self.random = random.Random(17)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.bl = bpy.context.scene
        self.world = bpy.data.worlds.new("dunya")
        self.bl.world = self.world
        self.world.use_nodes = True
        self.camera = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
        self.bl.collection.objects.link(self.camera)
        self.bl.camera = self.camera
        self._mats = {}

    def cue(self, n):
        """Start second of the nth sentence (1-based)."""
        return self.cues[min(n, len(self.cues))-1]["start"]

    # look -----------------------------------------------------------------
    def sky(self, low, high, strength=1.):
        nodes, links = self.world.node_tree.nodes, self.world.node_tree.links
        nodes.clear()
        geo, sep = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ")
        ramp, bg, out = nodes.new("ShaderNodeValToRGB"), nodes.new("ShaderNodeBackground"), nodes.new("ShaderNodeOutputWorld")
        ramp.color_ramp.elements[0].color = (*rgb(low), 1)
        ramp.color_ramp.elements[1].color = (*rgb(high), 1)
        ramp.color_ramp.elements[1].position = .55
        bg.inputs[1].default_value = strength
        links.new(geo.outputs["Generated"], sep.inputs[0])
        links.new(sep.outputs[2], ramp.inputs[0])
        links.new(ramp.outputs[0], bg.inputs[0])
        links.new(bg.outputs[0], out.inputs[0])

    def mat(self, color, rough=.4, metal=0., glow=0., alpha=1., tint=False, bump=0., scale=3., coat=0.):
        """glow is emission strength. tint takes the colour from object.color, whose alpha is the glow."""
        key = (color, rough, metal, glow, alpha, tint, bump, scale, coat)
        if key in self._mats:
            return self._mats[key]
        m = bpy.data.materials.new("m%d" % len(self._mats))
        m.use_nodes = True
        nodes, links = m.node_tree.nodes, m.node_tree.links
        p = nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*rgb(color), 1)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        p.inputs["Alpha"].default_value = alpha
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Emission Color"].default_value = (*rgb(color), 1)
        p.inputs["Emission Strength"].default_value = glow
        if tint:
            info, times = nodes.new("ShaderNodeObjectInfo"), nodes.new("ShaderNodeMath")
            times.operation = "MULTIPLY"
            times.inputs[1].default_value = glow
            links.new(info.outputs["Color"], p.inputs["Base Color"])
            links.new(info.outputs["Color"], p.inputs["Emission Color"])
            links.new(info.outputs["Alpha"], times.inputs[0])
            links.new(times.outputs[0], p.inputs["Emission Strength"])
        if bump:
            noise, b = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
            noise.noise_dimensions = "4D"
            noise.inputs["Scale"].default_value = scale
            noise.inputs["Detail"].default_value = 3
            b.inputs["Strength"].default_value = bump
            links.new(noise.outputs[0], b.inputs["Height"])
            links.new(b.outputs[0], p.inputs["Normal"])
            coord = nodes.new("ShaderNodeTexCoord")
            links.new(coord.outputs["Object"], noise.inputs["Vector"])
            m["noise"] = noise.name
        if alpha < 1:
            m.surface_render_method = "BLENDED"
            m.use_transparent_shadow = True
        self._mats[key] = m
        return m

    def ripple(self, mat, value):
        mat.node_tree.nodes[mat["noise"]].inputs["W"].default_value = value

    # objects --------------------------------------------------------------
    def put(self, mesh, at=(0, 0, 0), rot=(0, 0, 0), scale=1., parent=None, color=None):
        o = bpy.data.objects.new(mesh.name if mesh else "bos", mesh)
        o.location, o.rotation_euler = at, rot
        o.scale = (scale,)*3 if isinstance(scale, (int, float)) else scale
        o.parent = parent
        if color:
            self.tint(o, color)
        self.bl.collection.objects.link(o)
        return o

    def one(self, kind, mat, at=(0, 0, 0), size=(1, 1, 1), rot=(0, 0, 0), parent=None, **opts):
        return self.put(Shape().add(kind, mat, size=size, **opts).mesh(), at, rot, parent=parent)

    @staticmethod
    def tint(o, color, glow=1.):
        o.color = (*(rgb(color) if isinstance(color, str) else color), glow)

    def text(self, body, mat, at=(0, 0, 0), size=1., rot=(math.pi/2, 0, 0), depth=.08, align="CENTER", parent=None):
        c = bpy.data.curves.new("yazi", "FONT")
        c.font = bpy.data.fonts.load(str(FONT), check_existing=True)
        c.body, c.size, c.extrude, c.bevel_depth = body, size, depth*size, .003*size
        c.align_x, c.align_y = align, "BOTTOM_BASELINE"
        c.materials.append(mat)
        o = bpy.data.objects.new("yazi", c)
        o.location, o.rotation_euler, o.parent = at, rot, parent
        self.bl.collection.objects.link(o)
        return o

    def light(self, kind, at, power, color="#ffffff", size=1., aim=None, angle=60, shadow=None):
        """Shadows take most of the drawing time, so only spots and suns cast them unless asked."""
        data = bpy.data.lights.new("isik", kind)
        data.energy, data.color, data.use_shadow = power, rgb(color), kind in ("SPOT", "SUN") if shadow is None else shadow
        if kind == "AREA":
            # Keep soft highlights on characters without drawing the lamp's rectangle on glossy floors.
            data.size, data.specular_factor = size, .02
        elif kind == "SUN":
            data.angle = size
        else:
            data.shadow_soft_size = size
        if kind == "SPOT":
            data.spot_size, data.spot_blend = math.radians(angle), .6
        o = bpy.data.objects.new("isik", data)
        o.location = at
        if aim is not None:
            o.rotation_euler = (Vector(aim)-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        self.bl.collection.objects.link(o)
        return o

    def shot(self, at, aim, lens=40., focus=None, fstop=4., roll=0.):
        at, aim = Vector(at), Vector(aim)
        q = (aim-at).to_track_quat("-Z", "Y")
        self.camera.location = at
        self.camera.rotation_euler = (q @ Euler((0, 0, roll)).to_quaternion()).to_euler()
        d = self.camera.data
        d.lens, d.clip_end = lens, 600
        d.dof.use_dof = fstop > 0
        if fstop > 0:
            d.dof.focus_distance = (Vector(focus)-at).length if focus is not None else (aim-at).length
            d.dof.aperture_fstop = fstop

    # finish ---------------------------------------------------------------
    def finish(self, bloom=.6, threshold=1., haze=None, near=15., far=80., exposure=0., reflect=False, samples=24):
        s = self.bl
        s.render.engine = "BLENDER_EEVEE_NEXT"
        s.eevee.taa_render_samples = samples
        s.eevee.use_raytracing = reflect
        s.eevee.use_shadows = True
        s.view_settings.view_transform = "AgX"
        s.view_settings.look = "AgX - Medium High Contrast"
        s.view_settings.exposure = exposure
        s.use_nodes = True
        tree = s.node_tree
        tree.nodes.clear()
        layers, glare, out = (tree.nodes.new(n) for n in ("CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeComposite"))
        glare.glare_type = "BLOOM"
        glare.quality = "MEDIUM"
        for name, value in [("Threshold", threshold), ("Strength", bloom), ("Size", .6)]:
            if name in glare.inputs:
                glare.inputs[name].default_value = value
        image = layers.outputs["Image"]
        if haze:
            s.view_layers[0].use_pass_mist = True
            self.world.mist_settings.start, self.world.mist_settings.depth = near, far-near
            self.world.mist_settings.falloff = "LINEAR"
            mix = tree.nodes.new("CompositorNodeMixRGB")
            mix.inputs[2].default_value = (*rgb(haze), 1)
            tree.links.new(layers.outputs["Mist"], mix.inputs[0])
            tree.links.new(image, mix.inputs[1])
            image = mix.outputs[0]
        tree.links.new(image, glare.inputs["Image"])
        tree.links.new(glare.outputs[0], out.inputs[0])
        try:
            s.render.compositor_device = "GPU"
        except (AttributeError, TypeError):
            pass


def main():
    job = json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text(encoding="utf-8"))
    sys.path.insert(0, str(Path(__file__).parent))
    # Scene files import this module by name; share the running copy.
    sys.modules["sinema_kit"] = sys.modules["__main__"]
    spec = importlib.util.spec_from_file_location("sahneler", job["scenes"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for shot in job["shots"]:
        folder = Path(job["frames"])/shot["id"]
        folder.mkdir(parents=True, exist_ok=True)
        wanted = shot.get("only") or range(shot["frames"])
        todo = [f for f in wanted if not (folder/f"{f:05d}.jpg").is_file()]
        if not todo:
            continue
        s = Scene(shot, job["fps"])
        update = getattr(module, shot["scene"])(s)
        r = s.bl.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = job["width"], job["height"], 100
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 96
        r.use_persistent_data = True
        if job.get("samples"):
            s.bl.eevee.taa_render_samples = job["samples"]
        for f in todo:
            update(f/job["fps"])
            s.bl.frame_set(f)
            # Write under another name first: an interrupted run must not leave half a frame.
            part = folder/f"parca-{f:05d}.jpg"
            r.filepath = str(part)
            bpy.ops.render.render(write_still=True)
            part.replace(folder/f"{f:05d}.jpg")
        print("SAHNE", shot["id"], len(todo), flush=True)


if __name__ == "__main__":
    main()
