"""Y-up primitives, reusable assemblies, rigid transforms and Studio-compatible OBJ."""
import ast
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import math
import operator
from pathlib import Path
import re
import numpy as np

# Shared parts live here. Nothing outside this folder is resolved.
CATALOG = Path(__file__).resolve().parents[2]/"katalog"
UNITS = {"mm": 1, "cm": 10, "m": 1000}
NAME = r"[a-z0-9][a-z0-9-]{0,31}"
REF = re.compile(rf"(?:({NAME})/)?({NAME})(?:@(\d{{1,3}}))?")
PARAM = re.compile(r"[a-z][a-z0-9_]{0,23}")
# Values that are numbers. Inside a part with params they may also be arithmetic text.
NUMERIC = {"size", "at", "rotation", "start", "end", "diameter", "bevel", "twist", "range", "segments",
           "metal", "spin", "points", "count", "step", "around", "angle", "spread"}
ITEM = NUMERIC | {"shape", "color", "group", "anchor", "use", "with", "on"}
SOLID = ("shape", "size", "segments", "bevel", "range", "twist", "start", "end", "diameter", "points")
OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
FUNCTIONS = {"min": min, "max": max, "abs": abs, "sqrt": math.sqrt,
             "sin": lambda a: math.sin(math.radians(a)), "cos": lambda a: math.cos(math.radians(a))}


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


def ease(t):
    x = min(1,max(0,t))
    return x*x*(3-2*x)


def camera_matrix(yaw, elev):
    """Rows: screen right, screen up and the direction towards the viewer."""
    h,v = np.radians([yaw,elev])
    c,s,d,r = math.cos(h),math.sin(h),math.cos(v),math.sin(v)
    return np.array([[c,0,s],[s*r,d,-r*c],[-s*d,r,d*c]])


def evaluate(value, names):
    """A number, or arithmetic over the part's numeric parameters: + - * / min max abs sqrt sin cos."""
    if type(value) in (int, float):
        return value
    if not isinstance(value, str) or not 0 < len(value) <= 160:
        raise ValueError(f"Sayı veya ifade bekleniyor: {value!r}")

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name):
            if type(names.get(node.id)) not in (int, float):
                raise ValueError(f"Bilinmeyen sayı parametresi: {node.id}")
            return names[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            x = walk(node.operand)
            return -x if isinstance(node.op, ast.USub) else x
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS
                and node.args and not node.keywords):
            return FUNCTIONS[node.func.id](*map(walk, node.args))
        raise ValueError(f"İzin verilmeyen ifade: {value}")
    try:
        result = walk(ast.parse(value, mode="eval").body)
    except (SyntaxError, ZeroDivisionError, TypeError, OverflowError) as exc:
        hint = " Virgül içeren ifadeyi tırnak içine al." if value.count("(") != value.count(")") else ""
        raise ValueError(f"İfade hesaplanamadı: {value}.{hint}") from exc
    if not math.isfinite(result):
        raise ValueError(f"İfade sonlu değil: {value}")
    return result


def numbers(value, names):
    return [numbers(v, names) for v in value] if isinstance(value, list) else evaluate(value, names)


def whole(n, lo, hi, what):
    if type(n) is float and n.is_integer():
        n = int(n)
    if type(n) is not int or not lo <= n <= hi:
        raise ValueError(f"{what} için {lo}–{hi} arası tam sayı gir")
    return n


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
    if shape == "wire":
        # A cable through several points: one rod per segment.
        points = p.get("points")
        if not isinstance(points, list) or not 2 <= len(points) <= 64:
            raise ValueError("wire için 2–64 nokta gir")
        return np.concatenate([solid(dict(shape="rod", start=a, end=b, diameter=p["diameter"],
                                          segments=p.get("segments", 10))) for a, b in zip(points, points[1:])])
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


@dataclass
class Definition:
    key: str
    shapes: list
    params: dict
    points: dict
    home: str = None
    unit: str = None


def check(spec, value, key, name):
    if "choices" in spec and value not in spec["choices"]:
        raise ValueError(f"{key} • {name} için şunlardan birini seç: {', '.join(map(str, spec['choices']))}")
    lo, hi = spec.get("min", -math.inf), spec.get("max", math.inf)
    if not lo <= value <= hi:
        raise ValueError(f"{key} • {name} = {value:g}, izin verilen aralık {lo:g}–{hi:g}")


def definition(raw, key, home=None, unit=None):
    """A part: a plain list of items, or params, points and shapes."""
    if isinstance(raw, list):
        return Definition(key, raw, {}, {}, home, unit)
    if not isinstance(raw, dict):
        raise ValueError(f"{key} bir parça listesi veya tanımı olmalı")
    bad = set(raw) - {"title", "params", "points", "shapes", "unit"}
    if bad:
        raise ValueError(f"{key} tanınmayan alanlar {sorted(bad)}")
    shapes, params, points = raw.get("shapes"), raw.get("params") or {}, raw.get("points") or {}
    if not isinstance(shapes, list) or not shapes:
        raise ValueError(f"{key} için shapes listesi gerekli")
    if not isinstance(params, dict) or not isinstance(points, dict):
        raise ValueError(f"{key} params ve points sözlük olmalı")
    for name, spec in params.items():
        if (not isinstance(name, str) or not PARAM.fullmatch(name) or not isinstance(spec, dict)
                or "default" not in spec or set(spec) - {"default", "min", "max", "choices"}):
            raise ValueError(f"{key} • parametre tanımı hatalı: {name}")
        default = spec["default"]
        if isinstance(default, str):
            if set(spec) != {"default"} or not 0 < len(default) <= 32:
                raise ValueError(f"{key} • {name} metin parametresi yalnızca default alır")
        elif type(default) in (int, float) and math.isfinite(default):
            if not all(type(spec.get(k, 0)) in (int, float) for k in ("min", "max")):
                raise ValueError(f"{key} • {name} sınırları sayı olmalı")
            check(spec, default, key, name)
        else:
            raise ValueError(f"{key} • {name} için sayı veya ad gir")
    for name in points:
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9_-]{1,24}", name):
            raise ValueError(f"{key} • nokta adı hatalı: {name}")
    unit = raw.get("unit", unit)
    if unit is not None and unit not in UNITS:
        raise ValueError(f"{key} • unit için mm, cm veya m seç")
    return Definition(key, shapes, params, points, home, unit)


def bind(found, given, caller):
    """Parameter values for one use of a part, checked against its limits."""
    key = found.key
    given = {} if given is None else given
    if not isinstance(given, dict):
        raise ValueError(f"{key} • with bir sözlük olmalı")
    unknown = set(given) - set(found.params)
    if unknown:
        raise ValueError(f"{key} • bilinmeyen parametre: {', '.join(sorted(map(str, unknown)))}")
    names = {}
    for name, spec in found.params.items():
        if name not in given:
            names[name] = spec["default"]
            continue
        value = given[name]
        if isinstance(spec["default"], str):
            if isinstance(value, str) and value.startswith("$"):
                value = caller.get(value[1:])
            if not isinstance(value, str) or not 0 < len(value) <= 32:
                raise ValueError(f"{key} • {name} için bir ad veya renk yaz")
        else:
            value = evaluate(value, caller)
            check(spec, value, key, name)
        names[name] = value
    return names


def substitute(item, names):
    """Evaluate one item of a part with params: numbers from arithmetic, $name for text."""
    out = {}
    for key, value in item.items():
        if key in NUMERIC:
            out[key] = numbers(value, names)
        elif key in ("color", "group", "anchor", "on") and isinstance(value, str) and value.startswith("$"):
            if not isinstance(names.get(value[1:]), str):
                raise ValueError(f"Bilinmeyen metin parametresi: {value}")
            out[key] = names[value[1:]]
        else:
            out[key] = value
    return out


def copies(p):
    """Placements of one item: itself, a centred line or grid, or turns about the parent's Y axis."""
    if "count" in p and "around" in p:
        raise ValueError("count ile around birlikte kullanılamaz")
    if "count" in p:
        raw = p["count"]
        counts = [whole(n, 0, 64, "count") for n in (raw if isinstance(raw, list) else [raw, 1, 1])]
        if len(counts) != 3 or math.prod(counts) > 256:
            raise ValueError("count bir sayı veya [x, y, z] olmalı. En fazla 256 kopya.")
        step = vec(p.get("step", [0, 0, 0]))
        if math.prod(counts) > 1 and not step.any():
            raise ValueError("count için step gir")
        if isinstance(raw, list):
            offsets = [np.array([(i-(counts[0]-1)/2)*step[0], (j-(counts[1]-1)/2)*step[1],
                                 (k-(counts[2]-1)/2)*step[2]])
                       for i in range(counts[0]) for j in range(counts[1]) for k in range(counts[2])]
        else:
            offsets = [(i-(counts[0]-1)/2)*step for i in range(counts[0])]
        return [(o, None, str(i+1) if len(offsets) > 1 else "") for i, o in enumerate(offsets)]
    if "around" in p:
        raw = p["around"]
        if isinstance(raw, list):
            if not 1 <= len(raw) <= 64:
                raise ValueError("around için 1–64 açı gir")
            angles = raw
        else:
            n = whole(raw, 1, 64, "around")
            angles = [p.get("angle", 0) + i*p.get("spread", 360/n) for i in range(n)]
        return [(np.zeros(3), rot([0, a, 0]), str(i+1) if len(angles) > 1 else "") for i, a in enumerate(angles)]
    if "step" in p or "angle" in p or "spread" in p:
        raise ValueError("step için count, angle ve spread için around gerekli")
    return [(np.zeros(3), None, "")]


class Catalog:
    """Versioned part sheets from katalog/, and a record of what one model used."""

    def __init__(self, folder=CATALOG):
        self.folder = Path(folder)
        self.sheets, self.defs, self.used = {}, {}, {}

    def sheet(self, name):
        if name not in self.sheets:
            path = self.folder/f"{name}.yaml"
            if not path.is_file():
                raise ValueError(f"Katalog dosyası yok: katalog/{name}.yaml")
            from . import read  # the package is fully imported by the time a model is built
            data = read(path)
            where = f"katalog/{name}.yaml"
            if not isinstance(data, dict) or set(data) - {"version", "unit", "palette", "parts"}:
                raise ValueError(f"{where} alanları version, unit, palette ve parts olmalı")
            if data.get("version") != 1 or data.get("unit") not in UNITS:
                raise ValueError(f"{where} için version: 1 ve unit mm, cm veya m gerekli")
            palette, parts = data.get("palette") or {}, data.get("parts")
            if not isinstance(palette, dict) or not all(isinstance(v, str) and re.fullmatch("#[0-9a-fA-F]{6}", v)
                                                        for v in palette.values()):
                raise ValueError(f"{where} paleti #rrggbb renkleri içermeli")
            if not isinstance(parts, dict) or not all(isinstance(k, str) and re.fullmatch(rf"{NAME}@[1-9]\d{{0,2}}", k)
                                                      for k in parts):
                raise ValueError(f"{where} parça adları ad@sürüm biçiminde olmalı, örn. motor@1")
            data["palette"] = palette
            self.sheets[name] = data
        return self.sheets[name]

    def part(self, ref, home):
        found = REF.fullmatch(ref) if isinstance(ref, str) else None
        if not found:
            raise ValueError(f"Parça adı hatalı: {ref}")
        sheet, name, version = found.groups()
        sheet = sheet or home
        if sheet is None:
            raise ValueError(f"Katalog parçası için dosya adı yaz: <dosya>/{name}@<sürüm>")
        data = self.sheet(sheet)
        versions = sorted(int(k.split("@")[1]) for k in data["parts"] if k.split("@")[0] == name)
        if not versions:
            raise ValueError(f"katalog/{sheet}.yaml içinde {name} yok")
        if version is None:
            raise ValueError(f"Sürüm yaz: {sheet}/{name}@{versions[-1]}")
        key = f"{sheet}/{name}@{int(version)}"
        raw = data["parts"].get(f"{name}@{int(version)}")
        if raw is None:
            raise ValueError(f"{key} yok. Mevcut sürümler: {', '.join(map(str, versions))}")
        if key not in self.defs:
            self.defs[key] = definition(raw, key, sheet, data["unit"])
            self.used[key] = [0, self.digest(sheet, f"{name}@{int(version)}")]
        self.used[key][0] += 1
        return self.defs[key], data["palette"]

    def digest(self, sheet, part):
        """A short hash of what draws one part version: its text, the sheet's unit and colours."""
        data = self.sheet(sheet)
        text = json.dumps(dict(part=data["parts"][part], unit=data["unit"], palette=data["palette"]),
                          sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(text.encode()).hexdigest()[:10]

    def published(self):
        """Every part version of every sheet with its hash, as katalog/kilit.txt lists them."""
        rows = []
        for path in sorted(self.folder.glob("*.yaml")):
            for part in sorted(self.sheet(path.stem)["parts"]):
                rows.append(f"{path.stem}/{part} {self.digest(path.stem, part)}")
        return rows


def assemble(doc, catalog=None):
    catalog = catalog or Catalog()
    parts = []
    groups = set()
    anchors = {}
    palette = doc.get("palette") or {}
    library = doc.get("library") or {}
    model_unit = doc.get("unit")
    if model_unit is not None and model_unit not in UNITS:
        raise ValueError("unit için mm, cm veya m seç")
    built, local, units = {}, {}, set()

    def lookup(label, home):
        if not isinstance(label, str):
            raise ValueError(f"use bir ad olmalı: {label}")
        if home is None and "/" not in label and "@" not in label:
            if label not in library:
                raise ValueError(f"Kütüphanede yok: {label}")
            if label not in local:
                local[label] = definition(library[label], label)
            return local[label], {}
        return catalog.part(label, home)

    def register(name, group, at):
        if not isinstance(name, str) or not re.fullmatch(r"[\w.-]{1,48}", name):
            raise ValueError(f"İşaret adı hatalı: {name}")
        if name in anchors:
            raise ValueError("Aynı işaret iki kez kullanıldı")
        anchors[name] = (group, at)

    def expand(items, rotation, origin, parent, pivot, spin, path, names, home, colors, current):
        if len(path)>10:
            raise ValueError("İç içe model sınırı")
        if not isinstance(items, list):
            raise ValueError("Parça listesi bekleniyor")
        for raw in items:
            if not isinstance(raw, dict):
                raise ValueError("Her parça bir sözlük olmalı")
            bad = set(raw) - ITEM
            if bad:
                raise ValueError(f"Parçada tanınmayan alanlar {sorted(bad)}")
            # The model's own plain library keeps its values exactly as written.
            p = substitute(raw, names) if names or home else raw
            group = p.get("group",parent)
            if not isinstance(group, str) or not re.fullmatch(r'[\w-]{1,32}',group):
                raise ValueError("Geçersiz grup adı")
            base = origin
            if "on" in p:
                if p["on"] not in anchors:
                    raise ValueError(f"on için işaret önce tanımlanmalı: {p['on']}")
                base = anchors[p["on"]][1]
            for offset, turn, suffix in copies(p):
                place = vec(p.get("at",[0]*3)) + offset
                turned = rot(p.get("rotation",[0]*3))
                if turn is not None:
                    place, turned = turn @ place, turn @ turned
                at = rotation @ place + base
                m = rotation @ turned
                axis = at if "spin" in p else pivot
                speed = float(p.get("spin",spin))
                if "use" in p:
                    found, sheet_colors = lookup(p["use"], home)
                    if found.key in path:
                        raise ValueError("Döngüsel parça tanımı: " + " → ".join(path + [found.key]))
                    if "with" in p and not found.params:
                        raise ValueError(f"{found.key} parametre almaz")
                    inner = bind(found, p.get("with"), names) if found.params else {}
                    child, inner_unit = m, current
                    if found.unit is not None:
                        if current is not None and found.unit != current:
                            child = m*(UNITS[found.unit]/UNITS[current])
                        elif current is None:
                            units.add(found.unit)
                            if len(units) > 1:
                                raise ValueError("Farklı birimli katalog parçaları için parcalar.yaml içinde unit yaz")
                        inner_unit = found.unit
                    if "anchor" in p:
                        name = p["anchor"] + suffix
                        register(name, group, at)
                        for point, xyz in found.points.items():
                            register(f"{name}.{point}", group, child @ vec(numbers(xyz, inner)) + at)
                    expand(found.shapes, child, at, group, axis, speed, path+[found.key], inner,
                           found.home, sheet_colors, inner_unit)
                    continue
                if "anchor" in p:
                    register(p["anchor"] + suffix, group, at)
                name = p.get("color")
                rgb = palette.get(name, colors.get(name, name)) if isinstance(name, str) else name
                if not isinstance(rgb, str) or not re.fullmatch("#[0-9a-fA-F]{6}",rgb):
                    raise ValueError(f"Renk bulunamadı: {rgb}")
                key = json.dumps({k: p[k] for k in SOLID if k in p}, sort_keys=True, default=str)
                if key not in built:
                    built[key] = solid(p)
                mesh = built[key] @ m.T + at
                groups.add(group)
                parts.append(Part(group,rgb,mesh,axis,speed,float(p.get("metal",.12))))
                if len(parts)>1500:
                    raise ValueError("Çok fazla parça")
    if not isinstance(doc.get("assembly"), list):
        raise ValueError("assembly listesi gerekli")
    expand(doc["assembly"],np.eye(3),np.zeros(3),"base",np.zeros(3),0,[],{},None,{},model_unit)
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
