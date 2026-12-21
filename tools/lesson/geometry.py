"""Y-up primitives, reusable assemblies, rigid transforms and Studio-compatible OBJ."""
from collections import defaultdict
from dataclasses import dataclass
import math
import re
import numpy as np


def vec(p):
    v = np.asarray(p, float)
    if v.shape != (3,) or not np.isfinite(v).all() or abs(v).max() > 1e5:
        raise ValueError(f"XYZ bekleniyor: {p}")
    return v


def unit(v):
    size = np.linalg.norm(v)
    if size < 1e-10:
        raise ValueError("Sıfır uzunluklu parça")
    return v / size


def rot(angles):
    x, y, z = np.radians(vec(angles))
    a, b, c = np.cos([x, y, z])
    d, e, f = np.sin([x, y, z])
    return np.array([[c,-f,0],[f,c,0],[0,0,1]]) @ np.array(
        [[b,0,e],[0,1,0],[-e,0,b]]) @ np.array([[1,0,0],[0,a,-d],[0,d,a]])


def skin(rings, closed=True, caps=True):
    """Connect ordered rings. Closed rings encircle the local Y axis."""
    faces = []
    n = len(rings[0])
    for low, high in zip(rings, rings[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            faces.extend([[low[i],high[i],low[j]], [low[j],high[i],high[j]]])
    if caps:
        for i in range(1, n - 1):
            faces.extend([[rings[0][0],rings[0][i],rings[0][i+1]],
                          [rings[-1][0],rings[-1][i+1],rings[-1][i]]])
    return np.array(faces, float)


def solid(p):
    shape = p["shape"]
    if shape == "rod":
        start, end = vec(p["start"]), vec(p["end"])
        y = unit(end-start)
        x = unit(np.cross(y, [1,0,0] if abs(y[0]) < .9 else [0,0,1]))
        basis = np.stack((x,y,np.cross(x,y)))
        d = float(p["diameter"])
        mesh = solid(dict(shape="cylinder", size=[d,np.linalg.norm(end-start),d],
                          segments=p.get("segments", 10)))
        return mesh @ basis + (start+end)/2
    w, h, d = vec(p["size"])
    if min(w,h,d) <= 0:
        raise ValueError("Boyutlar pozitif olmalı")
    n = p.get("segments", 24)
    if type(n) is not int or not 4 <= n <= 96:
        raise ValueError("segments 4–96 olmalı")
    if shape == "box":
        path = [(-1,-1),(1,-1),(1,1),(-1,1)]
        return skin([[[x*w/2,y*h/2,z*d/2] for x,z in path] for y in [-1,1]])
    if shape == "cylinder":
        theta = np.arange(n)*math.tau/n
        bevel = min(w/5,d/5,h/3,float(p.get("bevel",0)))
        profile = [(0,-h/2),(0,h/2)]
        if bevel:
            profile = [(bevel,-h/2),(0,-h/2+bevel),(0,h/2-bevel),(bevel,h/2)]
        return skin([[[math.cos(a)*(w/2-b),y,math.sin(a)*(d/2-b)] for a in theta]
                     for b,y in profile])
    if shape == "arc":
        # size = outer diameter, height, radial thickness
        start, end = p.get("range",[0,360])
        if d >= w/2 or not 0 < end-start <= 360:
            raise ValueError("Geçersiz yay ölçüleri")
        return skin([[[math.cos(a)*r,y,math.sin(a)*r] for r,y in
                      [(w/2-d,-h/2),(w/2,-h/2),(w/2,h/2),(w/2-d,h/2)]]
                     for a in np.radians(np.linspace(start,end,n+1))], caps=end-start<360)
    if shape == "blade":
        # A tapered, elliptic airfoil with a changing angle of incidence.
        rings = []
        for u,r in [(0,.18),(.14,.46),(.48,.91),(.74,1),(.92,.8),(.985,.44),(1,.09)]:
            angle = p.get("twist",1)*(32-21*u)
            section = np.array([[0,math.sin(a)*h*r/2,math.cos(a)*d*r/2]
                                for a in np.arange(10)*math.tau/10])
            rings.append(section @ rot([angle,0,0]).T + [w*u,0,.07*d*u*u])
        return skin(rings)
    raise ValueError(f"Bilinmeyen şekil: {shape}")


@dataclass
class Part:
    group: str
    rgb: str
    mesh: np.ndarray
    pivot: np.ndarray
    spin: float
    metal: float


def assemble(doc):
    parts = []
    groups = set()
    anchors = {}
    palette = doc["palette"]
    built = {}
    def expand(items, rotation, origin, parent, pivot, spin, path):
        if len(path)>10:
            raise ValueError("İç içe model sınırı")
        for p in items:
            group = p.get("group",parent)
            if not re.fullmatch(r'[\w-]{1,32}',group):
                raise ValueError("Geçersiz grup adı")
            at = rotation @ vec(p.get("at",[0]*3)) + origin
            m = rotation @ rot(p.get("rotation",[0]*3))
            if "anchor" in p:
                if p["anchor"] in anchors:
                    raise ValueError("Aynı işaret iki kez kullanıldı")
                anchors[p["anchor"]] = (group,at)
            axis = at if "spin" in p else pivot
            speed = float(p.get("spin",spin))
            if "use" in p:
                label = p["use"]
                if label in path:
                    raise ValueError("Döngüsel parça tanımı")
                expand(doc["library"][label],m,at,group,axis,speed,path+[label])
                continue
            rgb = palette.get(p["color"],p["color"])
            if not re.fullmatch("#[0-9a-fA-F]{6}",rgb):
                raise ValueError(f"Renk bulunamadı: {rgb}")
            key = id(p)
            if key not in built:
                built[key] = solid(p)
            mesh = built[key] @ m.T + at
            groups.add(group)
            parts.append(Part(group,rgb,mesh,axis,speed,float(p.get("metal",.12))))
            if len(parts)>1500:
                raise ValueError("Çok fazla parça")
    expand(doc["assembly"],np.eye(3),np.zeros(3),"base",np.zeros(3),0,[])
    if not parts or sum(len(p.mesh) for p in parts)>45000:
        raise ValueError("Model boş veya 45.000 üçgeni aşıyor")
    return parts, groups, anchors


def obj_text(parts, shown):
    buckets = defaultdict(list)
    for p in parts:
        if p.group in shown:
            buckets[(p.group,p.rgb)].append(p.mesh)
    if not 1 <= len(buckets) <= 64:
        raise ValueError("OBJ için 1–64 grup/renk birleşimi gerekli")
    out = ["# Sahne • Y up • schematic"]
    lookup = {}
    for (group,rgb),meshes in buckets.items():
        out.extend([f"o {group}_{rgb[1:]}",f"usemtl sahne_{rgb[1:]}"])
        for face in np.concatenate(meshes).round(5):
            indices = []
            for v in face:
                k = tuple(v)
                if k not in lookup:
                    out.append("v %.6g %.6g %.6g" % k)
                    lookup[k] = len(lookup)+1
                indices.append(str(lookup[k]))
            out.append("f "+" ".join(indices))
    result = "\n".join(out)+"\n"
    if len(result)>3000000:
        raise ValueError("OBJ çok büyük")
    return result
