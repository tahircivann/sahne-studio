"""Named cameras, moves and exploded views, and label places, for lesson shots.

Each resolves to the plain numbers the renderer reads, so `--check` can print them and a
preset can always be replaced by its values in bolum.yaml.
"""
import math
import numpy as np

from .geometry import camera_matrix, ease, vec

# The model area of the 1920 × 1080 design plane, as in render.py, and where label centres may sit.
LEFT, TOP, WIDTH, HEIGHT = 744, 107, 1112, 802
AREA = (810, 140, 1790, 875)
SAMPLES = np.linspace(0, 1, 17)
# Start and end as (yaw, elevation) in degrees, and how much of the frame the target fills.
# Yaw 0 looks from +Z, yaw 180 from the front (-Z). Elevation 90 looks straight down.
CAMERAS = {
    "genel": ([(-24, 26), (16, 38)], .8),
    "tur": ([(-70, 28), (70, 34)], .8),
    "ustten": ([(0, 90)], .84),
    "alttan": ([(24, -46), (-10, -63)], .8),
    "onden": ([(166, 14), (194, 22)], .8),
    "yandan": ([(76, 14), (104, 22)], .8),
    "yakin": ([(-14, 24), (22, 36)], .62),
    "alttan-yakin": ([(-20, -22), (16, -32)], .62),
}
MOVES = {"yerine-otur": ("from", [.15, .7]), "cikar": ("to", [.45, .9])}
# dis: away from the middle of the model, along X or Z, or diagonally when neither leads.
AXES = {"y": (0, 1, 0), "-y": (0, -1, 0), "x": (1, 0, 0), "-x": (-1, 0, 0), "z": (0, 0, 1), "-z": (0, 0, -1),
        "dis": None}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def finite(n, lo, hi):
    return type(n) in (int, float) and math.isfinite(n) and lo <= n <= hi


class Scene:
    """Vertices of each group, to frame and check shots without drawing them."""

    def __init__(self, parts, anchors):
        self.anchors = anchors
        self.points = {}
        for group in sorted({p.group for p in parts}):
            mesh = np.concatenate([p.mesh.reshape(-1, 3) for p in parts if p.group == group])
            self.points[group] = np.unique(mesh.round(3), axis=0)
        cloud = np.concatenate(list(self.points.values()))
        self.size = float(np.linalg.norm(cloud.max(0) - cloud.min(0)))
        self.middle = (cloud.max(0) + cloud.min(0))/2
        self.half = np.maximum((cloud.max(0) - cloud.min(0))/2, 1e-6)

    def bounds(self, group):
        return self.points[group].min(0), self.points[group].max(0)

    def outward(self, group, name):
        low, high = self.bounds(group)
        x, _, z = ((low+high)/2 - self.middle)/self.half
        require(max(abs(x), abs(z)) > .05, f"{name} • dis yönü için {group} modelin ortasında olmamalı")
        if abs(x) >= 1.5*abs(z):
            return np.array([math.copysign(1, x), 0, 0])
        if abs(z) >= 1.5*abs(x):
            return np.array([0, 0, math.copysign(1, z)])
        return np.array([math.copysign(1, x), 0, math.copysign(1, z)])/math.sqrt(2)

    def under(self, group, others):
        """True when the group sits below another one that covers it, so it is not seen from above."""
        low, high = self.bounds(group)
        area = max(1e-9, (high[0]-low[0])*(high[2]-low[2]))
        for other in others:
            a, b = self.bounds(other)
            cover = max(0., min(high[0], b[0])-max(low[0], a[0])) * max(0., min(high[2], b[2])-max(low[2], a[2]))
            if high[1] <= a[1] + .01*self.size and cover >= .5*area:
                return True
        return False

    def cloud(self, groups, shifts):
        return np.concatenate([self.points[g] + shifts.get(g, 0) for g in groups])


def offsets(shot, t):
    """Group offsets at time t: fixed shifts, then eased moves from or to an offset."""
    shifts = {k: vec(d) for k, d in shot.get("shifts", {}).items()}
    for group, move in shot.get("moves", {}).items():
        start, end = move["interval"]
        x = ease((t-start)/(end-start))
        shifts[group] = vec(move["from"])*(1-x) if "from" in move else vec(move["to"])*x
    return shifts


def pose(shot, t):
    a, b = np.array(shot["camera"][0], float), np.array(shot["camera"][-1], float)
    yaw, elev, span, x, y, z = a + (b-a)*ease(t)
    return camera_matrix(yaw, elev), np.array([x, y, z]), HEIGHT/span


def screen(scene, shot, label, t):
    """Where a label's target appears in the design plane at time t."""
    cam, focus, zoom = pose(shot, t)
    target = label["target"]
    group, point = scene.anchors[target] if isinstance(target, str) else (label.get("group"), vec(target))
    u, v, _ = cam @ (point + offsets(shot, t).get(group, 0) - focus)*zoom
    return LEFT + WIDTH/2 + u, TOP + HEIGHT/2 - v


def aim(scene, shot, target, radius, name):
    """Groups to frame, or a sphere around an anchor or a point."""
    show = shot["show"]
    if target is None:
        return list(show), None
    if isinstance(target, str) and target in scene.points:
        require(target in show, f"{name} • kamera hedefi görünmüyor: {target}")
        return [target], None
    if isinstance(target, str):
        require(target in scene.anchors, f"{name} • kamera hedefi grup veya işaret olmalı: {target}")
        group, point = scene.anchors[target]
        require(group in show, f"{name} • kamera hedefi görünmüyor: {target}")
        return None, (point, group, radius)
    if isinstance(target, list) and target and all(isinstance(g, str) for g in target):
        require(set(target) <= set(show), f"{name} • kamera hedefindeki gruplar görünmeli")
        return list(target), None
    return None, (vec(target), None, radius)


def camera(scene, shot, spec, name):
    """Keyframes that keep the target inside the frame for the whole shot, moves included.

    The frame is centred on everything the target passes through during the shot. The camera does
    not follow a moving part, so the part is seen arriving or leaving.
    """
    if isinstance(spec, str):
        spec = {"preset": spec}
    require(isinstance(spec, dict) and not set(spec) - {"preset", "target", "from", "to", "fill", "radius"},
            f"{name} • kamera alanları preset, target, from, to, fill ve radius olabilir")
    require(spec.get("preset") in CAMERAS, f"{name} • kamera için birini seç: {', '.join(CAMERAS)}")
    keys, fill = CAMERAS[spec["preset"]]
    keys = [spec.get("from", keys[0])] + ([spec.get("to", keys[-1])] if len(keys) > 1 or "to" in spec else [])
    for key in keys:
        require(isinstance(key, (list, tuple)) and len(key) == 2 and finite(key[0], -720, 720)
                and finite(key[1], -90, 90), f"{name} • from ve to [yatay açı, yükseliş] olmalı")
    fill = spec.get("fill", fill)
    radius = spec.get("radius", .12*scene.size)
    require(finite(fill, .2, .98) and finite(radius, 1e-3, 1e5), f"{name} • fill 0,2–0,98 ve radius pozitif olmalı")
    groups, sphere = aim(scene, shot, spec.get("target"), radius, name)
    a, b = np.array(keys[0], float), np.array(keys[-1], float)

    def angles(t):
        return a + (b-a)*ease(t)

    times = SAMPLES if shot.get("moves") else [0.]
    if sphere:
        trail = np.array([sphere[0] + offsets(shot, t).get(sphere[1], 0) for t in times])
    else:
        trail = np.concatenate([scene.cloud(groups, offsets(shot, t)) for t in times])
    middle = (trail.min(0)+trail.max(0))/2

    def centre(t):
        cam = camera_matrix(*angles(t))
        uv = (trail-middle) @ cam[:2].T
        mid = (uv.min(0)+uv.max(0))/2
        return middle + cam[0]*mid[0] + cam[1]*mid[1]

    def reach(t, focus):
        cam = camera_matrix(*angles(t))
        shifts = offsets(shot, t)
        if sphere:
            du, dv = cam[:2] @ (sphere[0] + shifts.get(sphere[1], 0) - focus)
            return abs(du) + sphere[2], abs(dv) + sphere[2]
        return np.abs((scene.cloud(groups, shifts)-focus) @ cam[:2].T).max(0)

    end = centre(1)
    start = centre(0) if len(keys) > 1 else end
    need = 0.
    for t in SAMPLES:
        hu, hv = reach(t, start + (end-start)*ease(t))
        need = max(need, 2*hv/fill, 2*hu*HEIGHT/(WIDTH*fill))
    span = max(.01, math.ceil(need*100)/100)

    def row(key, focus):
        return [float(key[0]), float(key[1]), span, *(round(float(x), 2) + 0. for x in focus)]
    return [row(keys[0], start)] + ([row(keys[-1], end)] if len(keys) > 1 else [])


def move(scene, group, spec, name):
    """A named move: yerine-otur arrives from an offset, cikar leaves towards it."""
    if isinstance(spec, str):
        spec = {"preset": spec}
    require(isinstance(spec, dict), f"{name} • {group} hareketi bir ad veya sözlük olmalı")
    if "preset" not in spec:
        return spec
    require(spec["preset"] in MOVES and not set(spec) - {"preset", "axis", "distance", "interval"},
            f"{name} • hareket için birini seç: {', '.join(MOVES)}. Alanlar axis, distance, interval.")
    require(group in scene.points, f"{name} • hareket eden grup yok: {group}")
    require(spec.get("axis", "y") in AXES, f"{name} • axis için birini seç: {', '.join(AXES)}")
    kind, interval = MOVES[spec["preset"]]
    axis = spec.get("axis", "y")
    axis = scene.outward(group, name) if axis == "dis" else np.array(AXES[axis], float)
    along = scene.points[group] @ axis
    distance = spec.get("distance", round(max(1.3*float(along.max()-along.min()), .12*scene.size), 2))
    require(finite(distance, 1e-3, 1e4), f"{name} • distance pozitif bir sayı olmalı")
    return {kind: [round(float(x), 2) + 0. for x in axis*distance], "interval": list(spec.get("interval", interval))}


def explode(scene, shot, spec, name):
    """Fixed offsets that pull groups apart: dikey stacks them, radyal pushes them outwards."""
    if isinstance(spec, str):
        spec = {"mode": spec}
    require(isinstance(spec, dict) and spec.get("mode") in ("dikey", "radyal")
            and not set(spec) - {"mode", "groups", "base", "gap", "amount"},
            f"{name} • explode için dikey veya radyal seç. Alanlar groups, base, gap, amount.")
    groups = spec.get("groups", list(shot["show"]))
    require(isinstance(groups, list) and len(groups) >= 2 and set(groups) <= set(shot["show"]),
            f"{name} • explode için görünen en az iki grup gerekli")
    base = spec.get("base") or max(groups, key=lambda g: len(scene.points[g]))
    require(base in groups, f"{name} • explode tabanı listede olmalı: {base}")
    shifts = {}
    if spec["mode"] == "dikey":
        gap = spec.get("gap", .05*scene.size)
        require(finite(gap, 0, 1e4), f"{name} • gap sıfır veya pozitif olmalı")
        span = {g: (float(scene.points[g][:, 1].min()), float(scene.points[g][:, 1].max())) for g in groups}
        middle, close = sum(span[base])/2, .02*scene.size

        def layers(order):
            # Groups at the same height, like four propellers, move together.
            out = []
            for g in order:
                for layer in out:
                    if all(abs(x-y) < close for x, y in zip(span[g], span[layer[0]])):
                        layer.append(g)
                        break
                else:
                    out.append([g])
            return out
        others = [g for g in groups if g != base]
        top, bottom = span[base][1], span[base][0]
        for layer in layers(sorted((g for g in others if sum(span[g])/2 >= middle), key=lambda g: span[g][0])):
            lift = max(0., top + gap - min(span[g][0] for g in layer))
            shifts.update({g: [0., lift, 0.] for g in layer})
            top = max(span[g][1] for g in layer) + lift
        for layer in layers(sorted((g for g in others if sum(span[g])/2 < middle), key=lambda g: -span[g][1])):
            drop = min(0., bottom - gap - max(span[g][1] for g in layer))
            shifts.update({g: [0., drop, 0.] for g in layer})
            bottom = min(span[g][0] for g in layer) + drop
    else:
        amount = spec.get("amount", 1)
        require(finite(amount, 0, 10), f"{name} • amount 0–10 olmalı")
        cloud = scene.cloud(groups, {})
        centre = (cloud.min(0)+cloud.max(0))/2
        for g in groups:
            if g == base:
                continue
            points = scene.points[g]
            out = (points.min(0)+points.max(0))/2 - centre
            out[1] = 0
            size = np.linalg.norm(out)
            shifts[g] = (out/size*amount*.25*scene.size if size > .02*scene.size
                         else np.array([0, amount*.15*scene.size, 0]))
    return {g: [round(float(x), 2) + 0. for x in v] for g, v in shifts.items() if any(abs(x) > 1e-9 for x in v)}


def box(at, text):
    w = max(124, 15.5*len(text)+40)
    return at[0]-w/2, at[1]-25, at[0]+w/2, at[1]+25


def overlap(a, b):
    return max(0., min(a[2], b[2])-max(a[0], b[0])) * max(0., min(a[3], b[3])-max(a[1], b[1]))


def place(scene, shot):
    """Put each label without `at` beside its target, away from the model and other labels."""
    labels = shot.get("labels", [])
    taken = [box(l["at"], l["text"]) for l in labels if l.get("at", "auto") != "auto"]
    if len(taken) == len(labels):
        return
    cam, focus, zoom = pose(shot, 1)
    uv = (scene.cloud(shot["show"], offsets(shot, 1))-focus) @ cam[:2].T * zoom
    model = (LEFT+WIDTH/2+uv[:, 0].min(), TOP+HEIGHT/2-uv[:, 1].max(),
             LEFT+WIDTH/2+uv[:, 0].max(), TOP+HEIGHT/2-uv[:, 1].min())
    middle = ((model[0]+model[2])/2, (model[1]+model[3])/2)
    for label in labels:
        if label.get("at", "auto") != "auto":
            continue
        after = label.get("after", .07)
        x, y = np.mean([screen(scene, shot, label, t) for t in SAMPLES if t >= after]
                       or [screen(scene, shot, label, 1)], axis=0)
        half = box((0, 0), label["text"])[2]
        best = None
        for dx, dy in [(1, -1), (-1, -1), (1, 1), (-1, 1), (1, 0), (-1, 0), (0, -1), (0, 1)]:
            u = min(max(x+dx*250, AREA[0], LEFT+half+12), AREA[2], LEFT+WIDTH-half-12)
            v = min(max(y+dy*160, AREA[1], TOP+37), AREA[3], TOP+HEIGHT-37)
            here = box((u, v), label["text"])
            far = math.hypot(u-x, v-y)
            outward = ((u-x)*(x-middle[0]) + (v-y)*(y-middle[1])) / max(1., far*math.hypot(x-middle[0], y-middle[1]))
            score = (30*sum(overlap(here, other) for other in taken) + overlap(here, model)
                     + 12*abs(far-250) + (8000 if far < 90 else 0) - 3000*outward)
            if best is None or score < best[0]:
                best = (score, u, v, here)
        label["at"] = [int(round(best[1])), int(round(best[2]))]
        taken.append(best[3])


def framing(scene, shot, name):
    """Warnings for label targets that leave the model area while their label is shown."""
    found = []
    for label in shot.get("labels", []):
        times = [t for t in SAMPLES if t >= label.get("after", .07)] or [1.]
        out = 0
        for t in times:
            x, y = screen(scene, shot, label, t)
            out += not (LEFT <= x <= LEFT+WIDTH and TOP <= y <= TOP+HEIGHT)
        if out:
            found.append(f"{name} • '{label['text']}' işaretinin ucu çekimin %{round(100*out/len(times))} kadarında kadraj dışında")
    return found
