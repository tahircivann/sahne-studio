"""Coding interview videos from a bolum.yaml with `kind: kod`.

A shot shows a grid traversal, code with highlighted lines, worked examples, cards or a screen recording. Narration,
subtitles, the MP4, the YouTube page and the Studio film come from the same tools as the 3D lessons.
"""
import builtins
from functools import lru_cache
import io
import keyword
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tokenize
import weakref

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import yaml

from . import check_audio, check_captions, check_render, fields, read, require, text
from .audio import ffmpeg
from .export import project
from .geometry import ease

KIND = "kod"
WEB = Path(__file__).resolve().parents[2]/"web"
# The 1920 × 1080 design plane. The stage matches the 3D lessons and code alone sits inside its corners;
# a split shot puts code left, grid right.
STAGE = (744, 107, 1112, 802)
PANEL = (762, 125, 1076, 766)
CODE_SPLIT = (74, 196, 876, 706)
GRID_SPLIT = (1004, 150, 852, 752)
WHITE, MUTE, SOFT = "#f3f6ff", "#a3b8c9", "#ccdeeb"
# Screen recordings and pictures a shot can show in a browser window on the stage.
SCREEN_TYPES = {".mp4", ".mov", ".webm", ".png", ".jpg", ".jpeg"}
FOOTER = {"tr": "KODLAMA MÜLAKATI     /     ADIM ADIM ÇÖZÜM",
          "pl": "ROZMOWA TECHNICZNA     /     KROK PO KROKU"}
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
EVENTS = ("scan", "found", "pop", "push", "done", "end")
WEIGHT = dict(scan=.34, found=1.3, pop=.9, push=.8, done=1.0, end=1.2)
WATER, LAND = "#0f2c44", "#e9d28e"
ISLANDS = ["#b48cff", "#ffd166", "#5cb8ff", "#7ee081", "#ff9ad5", "#f4a261"]
CODE = dict(keyword="#c792ea", builtin="#7fdbca", method="#82aaff", string="#c3e88d", number="#f78c6c",
            comment="#6a8aa5", function="#ffcb6b", op="#89ddff", name="#dce6f2")
BUILTINS = set(dir(builtins)) | {"deque", "defaultdict", "heapq", "Counter"}
LANGUAGES = {".py": "PYTHON", ".md": "MARKDOWN", ".txt": "METİN"}
# Python 3.12+ splits f-strings (3.14+ also t-strings) into these tokens; all are drawn as strings.
STRING_PARTS = {getattr(tokenize, n) for n in ("FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END",
                "TSTRING_START", "TSTRING_MIDDLE", "TSTRING_END") if hasattr(tokenize, n)}
# A monospaced face for code: an explicit file, then common system fonts. Index pairs are regular, bold.
MONO = [(os.environ.get("SAHNE_MONO", ""), None, 0, 0), (str(WEB/"mono.ttf"), str(WEB/"mono-bold.ttf"), 0, 0),
        ("/System/Library/Fonts/Menlo.ttc", None, 0, 1), ("/System/Library/Fonts/SFNSMono.ttf", None, 0, 0),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 0, 0),
        ("/usr/share/fonts/TTF/DejaVuSansMono.ttf", "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf", 0, 0),
        ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/consolab.ttf", 0, 0)]


@lru_cache(maxsize=160)
def ui(size, weight):
    f = ImageFont.truetype(str(WEB/"manrope.ttf"), size)
    f.set_variation_by_axes([weight])
    return f


@lru_cache(maxsize=96)
def mono(size, bold=False):
    for regular, heavy, i, j in MONO:
        if regular and Path(regular).is_file():
            path, index = (heavy, j) if bold and heavy and Path(heavy).is_file() else (regular, j if bold and not heavy else i)
            return ImageFont.truetype(path, size, index=index)
    raise RuntimeError("Kod için eş aralıklı yazı tipi bulunamadı. SAHNE_MONO ile bir TTF dosyası göster.")


def rgb(color, alpha=255):
    return tuple(bytes.fromhex(color[1:])) + (alpha,)


def mixed(a, b, x):
    x = min(1., max(0., x))
    return "#" + "".join(f"{round(p + (q-p)*x):02x}" for p, q in zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:])))


# Validation ----------------------------------------------------------------------------------------

def spans(value, count, where):
    """Line ranges from 7, "7", "7-9" or "7-9, 12", inside 1..count."""
    if value in (None, ""):
        return []
    parts = [value] if isinstance(value, int) else str(value).split(",") if isinstance(value, str) else None
    require(parts is not None, where + " için satır numarası veya \"7-9\" gibi bir aralık yaz")
    out = []
    for part in parts:
        found = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", str(part))
        require(found, where + f" satır aralığı hatalı: {part}")
        a = int(found.group(1))
        b = int(found.group(2) or a)
        require(1 <= a <= b <= count, where + f" satırı 1–{count} arasında olmalı: {part}")
        out.append((a, b))
    return out


def traverse(grid, algo):
    """Events of the textbook scan: each cell, then BFS or an iterative DFS from every new piece of land.

    Cells are marked when they enter the queue or stack, as in the code shown in the video.
    """
    rows, cols = len(grid), len(grid[0]) if grid else 0
    island, events, count = {}, [], 0
    for r in range(rows):
        for c in range(cols):
            fresh = grid[r][c] == "1" and (r, c) not in island
            events.append(("scan", (r, c), "kara" if fresh else "su" if grid[r][c] != "1" else "işaretli"))
            if not fresh:
                continue
            count += 1
            island[(r, c)] = count
            events.append(("found", (r, c), count))
            frontier = [(r, c)]
            while frontier:
                x, y = frontier.pop(0) if algo == "bfs" else frontier.pop()
                events.append(("pop", (x, y), count))
                for dx, dy in DIRS:
                    nx, ny = x+dx, y+dy
                    if 0 <= nx < rows and 0 <= ny < cols and grid[nx][ny] == "1" and (nx, ny) not in island:
                        island[(nx, ny)] = count
                        frontier.append((nx, ny))
                        events.append(("push", (nx, ny), count))
            events.append(("done", (r, c), count))
    events.append(("end", None, count))
    return events


def replay(events):
    """The board after each event."""
    cursor = current = None
    island, frontier, popped, first, count, out = {}, [], set(), {}, 0, []
    for kind, cell, value in events:
        if kind == "scan":
            cursor, current = cell, None
        elif kind == "found":
            count = value
            island[cell] = value
            first[value] = cell
            frontier.append(cell)
        elif kind == "pop":
            frontier.remove(cell)
            popped.add(cell)
            current = cell
        elif kind == "push":
            island[cell] = value
            frontier.append(cell)
        elif kind == "done":
            current = None
        else:
            cursor = None
        out.append(dict(cursor=cursor, current=current, island=dict(island), frontier=list(frontier),
                        popped=set(popped), first=dict(first), count=count))
    return out


def window(events, islands, where):
    """Events from the scan that finds island a up to the end of island b, or of the scan ("son")."""
    require(isinstance(islands, list) and len(islands) == 2, where + " islands için [ilk, son] yaz")
    found = [i for i, e in enumerate(events) if e[0] == "found"]
    done = [i for i, e in enumerate(events) if e[0] == "done"]
    a, b = islands
    require(type(a) is int and 1 <= a <= len(found), where + f" ilk ada 1–{len(found)} olmalı")
    require(b == "son" or type(b) is int and a <= b <= len(found), where + " son ada sayısı veya \"son\" olmalı")
    start = 0 if a == 1 else done[a-2]+1
    stop = len(events) if b == "son" else done[b-1]+1
    return start, stop


def label(event, algo):
    kind, cell, value = event
    where = f"({cell[0]},{cell[1]})" if cell else ""
    into, out = ("kuyruğa", "kuyruktan") if algo == "bfs" else ("yığına", "yığından")
    return {"scan": f"{where} {value}" + ("" if value == "kara" else ", geç"),
            "found": f"{where} yeni ada • ada {value}",
            "pop": f"{where} {out} çıktı",
            "push": f"{where} işaretlendi, {into} girdi",
            "done": f"Ada {value} tamamlandı",
            "end": f"Tarama bitti • {value} ada"}[kind]


def load(path):
    path = Path(path).resolve()
    doc = read(path)
    fields(doc, "version kind title brand series edition subject render audio sources grids code screens shots", "Bölüm")
    require(doc.get("version") == 1 and doc.get("kind") == KIND, "version: 1 ve kind: kod gerekli")
    for key, limit in [("title", 64), ("brand", 10), ("series", 44), ("edition", 5), ("subject", 48)]:
        require(text(doc.get(key), limit), key)
    check_render(doc["render"], "fps height accent highlight footer background reveal")
    check_audio(doc["audio"])
    sources = doc.get("sources")
    require(isinstance(sources, dict) and sources and all(isinstance(v, str) and v.startswith("https://")
            for v in sources.values()), "sources içinde ad: https://… bağlantıları gerekli")
    grids = doc.get("grids") or {}
    require(isinstance(grids, dict), "grids bir sözlük olmalı")
    for name, rows in grids.items():
        require(isinstance(rows, list) and len(rows) <= 12 and len({len(r) for r in rows if isinstance(r, str)}) <= 1
                and all(isinstance(r, str) and re.fullmatch("[01]{1,16}", r) for r in rows),
                f"grid {name}: en fazla 12 satır ve 16 sütun, aynı uzunlukta 0/1 dizileri")
    codes = {}
    for name, spec in (doc.get("code") or {}).items():
        spec = {"text": spec} if isinstance(spec, str) else spec
        fields(spec, "text file marks", "kod " + str(name))
        source = spec.get("text")
        require(isinstance(source, str) and 0 < len(source) <= 4000 and "\t" not in source,
                f"kod {name}: en fazla 4000 karakter, sekme yerine boşluk")
        lines = source.rstrip("\n").split("\n")
        require(len(lines) <= 40 and all(len(line) <= 80 for line in lines), f"kod {name}: en fazla 40 satır ve satırda 80 karakter")
        require(text(spec.get("file", "kod.py"), 40), f"kod {name}: file en fazla 40 karakter")
        marks = spec.get("marks") or {}
        require(isinstance(marks, dict) and set(marks) <= set(EVENTS), f"kod {name}: marks için {', '.join(EVENTS)} kullan")
        codes[name] = dict(lines=lines, file=spec.get("file", "kod.py"),
                           marks={k: spans(v, len(lines), f"kod {name} marks {k}") for k, v in marks.items()})
    doc["grids"], doc["code"] = grids, codes
    # Files beside bolum.yaml. They are checked when the episode is drawn, so --check runs without them.
    screens = {}
    require(isinstance(doc.get("screens") or {}, dict), "screens bir sözlük olmalı")
    for name, spec in (doc.get("screens") or {}).items():
        spec = {"file": spec} if isinstance(spec, str) else spec
        require(isinstance(spec, dict), f"ekran {name}: dosya yolu ya da file ve url yaz")
        fields(spec, "file url", "ekran "+str(name))
        file, url = spec.get("file"), spec.get("url", "")
        require(isinstance(name, str) and re.fullmatch(r"[a-z0-9_-]{1,36}", name) and isinstance(file, str)
                and Path(file).suffix.lower() in SCREEN_TYPES, f"ekran {name}: file için {', '.join(sorted(SCREEN_TYPES))} kullan")
        require(url == "" or text(url, 60), f"ekran {name}: url en fazla 60 karakter")
        screens[name] = {"file": (path.parent/file).resolve(), "url": url}
    doc["screens"] = screens
    shots = doc.get("shots")
    require(isinstance(shots, list) and 1 <= len(shots) <= 80, "1–80 sahne gir")
    ids = set()
    for s in shots:
        fields(s, "id section title lines captions refs view beats focus", "Sahne")
        name = s.get("id")
        require(isinstance(name, str) and re.fullmatch(r"[a-z0-9_-]{1,36}", name) and name not in ids,
                f"Sahne kimliği hatalı veya yinelenmiş: {name}")
        ids.add(name)
        require(text(s.get("title"), 55) and len(s["title"].splitlines()) <= 2 and text(s.get("section"), 32), name+" başlık")
        view = s.get("view") or {}
        fields(view, "grid code excerpt play solved neighbors cases cards screen", name+" view")
        s["view"] = view
        split = "code" in view and "grid" in view
        s["layout"] = "split" if split else "stage"
        lines = s.get("lines", [])
        require(isinstance(lines, list) and len(lines) <= 5 and all(text(x, 45) for x in lines)
                and (split or lines), name+" için 1–5 madde yaz")
        s["lines"] = lines
        kinds = [k for k in ("grid", "code", "cases", "cards", "screen") if k in view]
        require(len(kinds) <= (2 if split else 1), name+" view içinde grid, code, cases, cards veya screen alanlarından birini seç")
        if "grid" in view:
            require(view["grid"] in grids, name+f" grid bulunamadı: {view['grid']}")
        if "code" in view:
            require(view["code"] in codes, name+f" kod bulunamadı: {view['code']}")
            count = len(codes[view["code"]]["lines"])
            excerpt = spans(view.get("excerpt"), count, name+" excerpt")
            require(len(excerpt) <= 1, name+" excerpt tek bir aralık olmalı")
            s["excerpt"] = excerpt[0] if excerpt else (1, count)
        else:
            require("excerpt" not in view, name+" excerpt için code gerekli")
        rows = grids.get(view.get("grid"), [])
        if "play" in view:
            play = view["play"]
            require("grid" in view and rows, name+" play için dolu bir grid gerekli")
            fields(play, "algo islands", name+" play")
            require(play.get("algo", "bfs") in ("bfs", "dfs"), name+" algo için bfs veya dfs seç")
            s["algo"] = play.get("algo", "bfs")
            s["events"] = traverse(rows, s["algo"])
            s["states"] = replay(s["events"])
            s["window"] = window(s["events"], play.get("islands", [1, "son"]), name)
        if view.get("solved"):
            require("grid" in view and "play" not in view, name+" solved için grid gerekli")
            events = traverse(rows, "bfs")
            s["final"] = replay(events)[-1] if rows else None
        if "neighbors" in view:
            cell = view["neighbors"]
            require(isinstance(cell, list) and len(cell) == 2 and rows and all(type(v) is int for v in cell)
                    and 0 <= cell[0] < len(rows) and 0 <= cell[1] < len(rows[0]), name+" neighbors için [satır, sütun] yaz")
        if "cases" in view:
            cases = view["cases"]
            require(isinstance(cases, list) and 1 <= len(cases) <= 4, name+" için 1–4 örnek yaz")
            for case in cases:
                fields(case, "grid label result", name+" örnek")
                require(case.get("grid") in grids and text(case.get("label"), 24) and text(str(case.get("result", "")), 12),
                        name+" örneğinde grid, label ve result gerekli")
        if "cards" in view:
            cards = view["cards"]
            require(isinstance(cards, list) and 1 <= len(cards) <= 3, name+" için 1–3 kart yaz")
            for card in cards:
                fields(card, "label value note", name+" kart")
                require(text(card.get("label"), 20) and text(card.get("value"), 14) and
                        ("note" not in card or text(card["note"], 60)), name+" kartında label, value ve kısa note olmalı")
        check_captions(doc, s, name)
        if "screen" in view:
            # One recording for the shot, or one per sentence; the same name on adjacent sentences plays on.
            names = view["screen"]
            names = [names]*len(s["captions"]) if isinstance(names, str) else names
            require(isinstance(names, list) and len(names) == len(s["captions"]) and all(n in screens for n in names),
                    name+" screen için screens içindeki bir ad ya da her cümle için bir ad yaz")
            s["screen"] = names
        if "beats" in s:
            beats = s["beats"]
            require("play" in view, name+" beats için play gerekli")
            size = s["window"][1]-s["window"][0]
            require(isinstance(beats, list) and len(beats) == len(s["captions"]) and all(type(b) is int and b >= 0 for b in beats)
                    and sum(beats) == size, name+f" beats her cümle için bir sayı olmalı ve toplamı {size} etmeli")
        if "focus" in s:
            require("code" in view and "play" not in view, name+" focus için play olmadan code gerekli")
            focus = s["focus"]
            count = len(codes[view["code"]]["lines"])
            require(isinstance(focus, list) and len(focus) == len(s["captions"]), name+" focus her cümle için bir değer almalı")
            s["focus"] = [spans(f, count, name+" focus") for f in focus]
    doc["catalog"], doc["warnings"] = {}, []
    return doc


def describe(doc):
    """Lines for --check: the events each animated shot plays, to count beats against."""
    rows = []
    for s in doc["shots"]:
        if "window" not in s:
            continue
        start, stop = s["window"]
        beats = s.get("beats")
        rows.append(f"Olaylar • {s['id']} • {stop-start} olay" + (" • beats " + " + ".join(map(str, beats)) if beats else ""))
        for i, event in enumerate(s["events"][start:stop]):
            rows.append(f"   {i:2d}  {label(event, s['algo'])}")
    return rows


# Drawing -------------------------------------------------------------------------------------------

def tokens(lines, python=True):
    """(line, column, text, kind) for Python source, plain text if it does not tokenize."""
    if not python:
        # Prompts and notes: only headings are coloured.
        return [(i, 0, line, "comment" if line.startswith("#") else "name") for i, line in enumerate(lines, 1)]
    source = "\n".join(lines) + "\n"
    out, previous = [], None
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            kind = None
            if tok.type == tokenize.NAME:
                kind = ("keyword" if keyword.iskeyword(tok.string) else "function" if previous == "def"
                        else "method" if previous == "." else "builtin" if tok.string in BUILTINS else "name")
            elif tok.type == tokenize.STRING or tok.type in STRING_PARTS:
                kind = "string"
            elif tok.type == tokenize.NUMBER:
                kind = "number"
            elif tok.type == tokenize.COMMENT:
                kind = "comment"
            elif tok.type == tokenize.OP:
                kind = "op"
            if kind:
                for k, piece in enumerate(tok.string.split("\n")):
                    out.append((tok.start[0]+k, tok.start[1] if k == 0 else 0, piece, kind))
            if tok.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.COMMENT):
                previous = tok.string
    except (tokenize.TokenError, IndentationError, SyntaxError):
        out = [(i, 0, line, "name") for i, line in enumerate(lines, 1)]
    return out


def wrap(message, font, width):
    words, lines = message.split(), []
    for word in words:
        if lines and font.getlength(lines[-1] + " " + word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


class Design:
    """Frames for a coding episode, with the same surface the lesson movie writer uses."""

    def __init__(self, doc):
        self.doc = doc
        opts = doc["render"]
        self.accent, self.warm = opts["accent"], opts["highlight"]
        self.colors = [self.accent, self.warm] + ISLANDS
        self.s = opts["height"]/1080
        self.fps = opts["fps"]
        self.reveal = opts.get("reveal", .55)
        self.size = self.pt(1920, 1080)
        self.footer = opts.get("footer") or FOOTER.get(doc["audio"].get("language", "tr"), FOOTER["tr"])
        self.backs, self.layers, self.times = {}, {}, {}
        self.current = None
        self.clips, self.shown, self.tmp = {}, None, None

    def pt(self, x, y):
        return round(x*self.s), round(y*self.s)

    def box(self, x0, y0, x1, y1):
        return [self.pt(x0, y0), self.pt(x1, y1)]

    def text(self, g, x, y, msg, size, fill=WHITE, weight=650, anchor="lm", limit=None, face=None):
        msg = str(msg)
        sz = round(size*self.s)
        make = face or (lambda n: ui(n, weight))
        f = make(sz)
        if limit and f.getlength(msg) > limit*self.s:
            sz = int(sz*limit*self.s/f.getlength(msg))
            require(sz >= 14*self.s, f"Metin çok uzun: {msg}")
            f = make(sz)
        g.text(self.pt(x, y), msg, font=f, fill=fill, anchor=anchor)

    # Backgrounds and the static layout of each shot

    def backdrop(self, layout):
        if layout in self.backs:
            return self.backs[layout]
        w, h = self.size
        y, x = np.ogrid[0:1080:h*1j, 0:1920:w*1j]
        cx, cy = (1290, 477) if layout == "stage" else (1430, 520)
        glow = np.exp(-((x-cx)/538)**2-((y-cy)/489)**2)
        base, light = (np.array(list(bytes.fromhex(c[1:]))) for c in self.doc["render"].get("background", ["#08111e", "#1c333c"]))
        image = Image.fromarray(np.clip(base+glow[..., None]*light, 0, 255).astype("uint8"))
        g = ImageDraw.Draw(image, "RGBA")
        if layout == "stage":
            for a in range(772, 1856, 48):
                g.line([self.pt(a, 107), self.pt(a, 909)], (171, 219, 243, 12))
            for b in range(124, 910, 48):
                g.line([self.pt(744, b), self.pt(1856, b)], (171, 219, 243, 12))
            left, top, width, height = STAGE
            for i in [0, 1]:
                for j in [0, 1]:
                    a, b = left+width*i, top+height*j
                    g.line([self.pt(a+24*(1-i*2), b), self.pt(a, b), self.pt(a, b+24*(1-j*2))], "#527080", max(1, round(self.s*2)))
            g.line([self.pt(74, 906), self.pt(695, 906)], "#263c54")
            self.text(g, 78, 867, self.footer, 19, "#839eb3", 700, limit=609)
        for k, r in enumerate([20, 34, 26]):
            g.rounded_rectangle([self.pt(78+k*13, 57-r/2), self.pt(85+k*13, 57+r/2)], 3, self.accent)
        self.text(g, 130, 56, self.doc["brand"], 30, WHITE, 800)
        self.text(g, 294, 57, self.doc["series"]+"    /    "+self.doc["edition"], 21, MUTE, 700)
        self.text(g, 1856, 57, self.doc["subject"], 22, WHITE, 700, "rm")
        self.backs[layout] = image
        return image

    def static(self, shot):
        view = shot["view"]
        return not ("play" in view or "screen" in view or shot.get("focus") or shot["layout"] == "split")

    def layout(self, index, shot, caption, visible):
        base = self.backdrop(shot["layout"]).copy()
        g = ImageDraw.Draw(base, "RGBA")
        count = len(self.doc["shots"])
        if shot["layout"] == "split":
            self.text(g, 78, 150, f"{index+1:02d}    /    {shot['section']}", 25, self.accent, 800, limit=400)
            head = ui(round(25*self.s), 800)
            width = head.getlength(f"{index+1:02d}    /    {shot['section']}")/self.s
            self.text(g, 78+width+34, 150, " ".join(shot["title"].split()), 25, WHITE, 800, limit=870-width-34)
        else:
            self.text(g, 78, 170, f"{index+1:02d}    /    {shot['section']}", 25, self.accent, 800, limit=609)
            title = shot["title"].splitlines()
            for i, line in enumerate(title):
                self.text(g, 74, 275+i*93, line, 81, WHITE, 800, limit=626)
            y = 461 if len(title) > 1 else 383
            for i, line in enumerate(shot["lines"]):
                if i >= visible:
                    break
                color = self.accent if i == visible-1 else MUTE
                g.rounded_rectangle([self.pt(81, y-4), self.pt(100, y+4)], 3, color)
                self.text(g, 124, y, line, 33, WHITE if i == visible-1 else SOFT, 650, limit=565)
                y += 61
        if self.static(shot):
            self.stage(base, g, shot, 0.)
        if caption:
            self.text(g, 960, 988, caption, 39, WHITE, 650, "mm", 1690)
        self.text(g, 78, 987, f"{index+1:02d}", 23, self.accent, 800)
        self.text(g, 1856, 987, f"{count:02d}", 23, MUTE, 800, "rm")
        g.rectangle([self.pt(0, 1069), self.pt(1920, 1080)], "#284355")
        return base

    def frame(self, index, frame):
        shot = self.doc["shots"][index]
        sec = frame/self.fps
        caption = next((c["text"] for c in shot["cues"] if c["start"] <= sec < c["end"]), "")
        lines = shot["lines"]
        visible = len(lines) if not self.reveal else min(len(lines), 1+int(sec/self.reveal))
        key = index, caption, visible
        if key != self.current:
            self.base = self.layout(index, shot, caption, visible)
            self.current = key
        image = self.base.copy()
        g = ImageDraw.Draw(image, "RGBA")
        if not self.static(shot):
            self.stage(image, g, shot, sec)
        g.rectangle([self.pt(0, 1069), self.pt(1920*(shot["start"]+frame+1)/self.doc["frames"], 1080)], self.accent)
        return image

    def stage(self, image, g, shot, sec):
        view = shot["view"]
        if shot["layout"] == "split":
            self.code(image, g, shot, CODE_SPLIT, sec)
            self.grid(g, shot, GRID_SPLIT, sec)
        elif "code" in view:
            self.code(image, g, shot, PANEL, sec)
        elif "grid" in view:
            self.grid(g, shot, STAGE, sec)
        elif "cases" in view:
            self.cases(g, view["cases"], STAGE)
        elif "cards" in view:
            self.cards(g, view["cards"], STAGE)
        elif "screen" in view:
            self.screen(image, g, shot, sec)

    # A screen recording in a browser window

    def screen(self, image, g, shot, sec):
        cues, names = shot["cues"], shot["screen"]
        k = max((i for i, c in enumerate(cues) if c["start"] <= sec), default=0)
        first = k
        while first and names[first-1] == names[k]:
            first -= 1
        since = max(0., sec-(cues[first]["start"] if first else 0.))
        x, y, w, h = PANEL
        bar = 44
        g.rounded_rectangle(self.box(x, y, x+w, y+h), round(16*self.s), "#0c1826", "#2b4458", max(1, round(1.5*self.s)))
        for i, color in enumerate(["#ff6b5f", "#ffc94d", "#3fd17a"]):
            cx, cy = x+26+i*20, y+bar/2
            g.ellipse(self.box(cx-6, cy-6, cx+6, cy+6), color)
        url = self.doc["screens"][names[k]]["url"]
        if url:
            g.rounded_rectangle(self.box(x+110, y+9, x+w-110, y+bar-9), round(13*self.s), "#172a3c")
            self.text(g, x+w/2, y+bar/2+1, url, 19, SOFT, 600, "mm", limit=w-260)
        box = self.pt(x+6, y+bar), self.pt(w-12, h-bar-6)
        picture, mask = self.picture(names[k], box[1], since)
        (bx, by), (bw, bh) = box
        image.paste(picture, (bx+(bw-picture.width)//2, by+(bh-picture.height)//2), mask)

    def picture(self, name, size, sec):
        """The frame of a recording at a time since it started, fitted to a size; a picture never changes."""
        if name not in self.clips:
            file = self.doc["screens"][name]["file"]
            require(file.is_file(), f"Ekran kaydı bulunamadı: {file}")
            if self.tmp is None:
                self.tmp = tempfile.mkdtemp(prefix="sahne-ekran-")
                weakref.finalize(self, shutil.rmtree, self.tmp, True)
            folder = Path(self.tmp)/name
            folder.mkdir()
            fit = f"scale={size[0]}:{size[1]}:force_original_aspect_ratio=decrease:flags=lanczos"
            still = file.suffix.lower() in {".png", ".jpg", ".jpeg"}
            subprocess.run([ffmpeg(), "-v", "error", "-nostdin", "-i", str(file), "-vf", fit if still else f"fps={self.fps},{fit}",
                            "-q:v", "2"]+(["-frames:v", "1"] if still else [])+[str(folder/"%05d.jpg")], check=True)
            frames = sorted(folder.glob("*.jpg"))
            require(frames, f"Ekran kaydı okunamadı: {file}")
            with Image.open(frames[0]) as first:
                mask = Image.new("L", first.size, 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, mask.width-1, mask.height-1], round(10*self.s), 255)
            self.clips[name] = frames, mask
        frames, mask = self.clips[name]
        path = frames[min(len(frames)-1, int(sec*self.fps))]
        if not self.shown or self.shown[0] != path:
            with Image.open(path) as im:
                self.shown = path, im.convert("RGB")
        return self.shown[1], mask

    # Timing of a traversal against the narration

    def schedule(self, shot):
        key = shot["id"]
        if key in self.times:
            return self.times[key]
        start, stop = shot["window"]
        events = shot["events"][start:stop]
        cues = shot["cues"]
        if shot.get("beats"):
            groups, i = [], 0
            for k, n in enumerate(shot["beats"]):
                a = cues[k]["start"]+.15
                b = cues[k+1]["start"] if k+1 < len(cues) else cues[k]["start"]+.9*(cues[k]["end"]-cues[k]["start"])
                groups.append((events[i:i+n], a, max(a+.1, b)))
                i += n
        else:
            groups = [(events, cues[0]["start"]+.15, cues[-1]["start"]+.9*(cues[-1]["end"]-cues[-1]["start"]))]
        times = []
        for chunk, a, b in groups:
            total = sum(WEIGHT[e[0]] for e in chunk) or 1
            t = a
            for e in chunk:
                d = (b-a)*WEIGHT[e[0]]/total
                times.append((t, t+d))
                t += d
        self.times[key] = times
        return times

    def moment(self, shot, sec):
        """The board, the current event, its progress and the previous event, at a time in the shot."""
        if "window" not in shot:
            return shot.get("final"), None, 1., None
        start, _ = shot["window"]
        times = self.schedule(shot)
        j = max((i for i, (a, _) in enumerate(times) if a <= sec), default=-1)
        before = shot["states"][start-1] if start else None
        if j < 0:
            return before, None, 1., None
        a, b = times[j]
        previous = shot["events"][start+j-1] if start+j else None
        return shot["states"][start+j], shot["events"][start+j], (sec-a)/max(1e-6, b-a), (previous, a)

    # Code panel

    def layer(self, shot, rect):
        name = shot["view"]["code"]
        key = name, shot["excerpt"], rect
        if key in self.layers:
            return self.layers[key]
        spec = self.doc["code"][name]
        first, last = shot["excerpt"]
        shown = spec["lines"][first-1:last]
        indent = min((len(line)-len(line.lstrip(" ")) for line in shown if line.strip()), default=0)
        x, y, w, h = rect
        header, pad = 50, 22
        digits = len(str(last))
        longest = max(len(line)-indent for line in shown) + digits + 2
        advance = mono(100).getlength("M")/100
        size = max(17, min(30, int((w-2*pad)/(longest*advance))))
        while size > 17 and mono(round(size*self.s)).getlength("M"*longest)/self.s > w-2*pad:
            size -= 1
        height = size*1.5
        visible = max(1, int((h-header-2*pad)//height))
        # The drawn step of a letter, so text after a long string stays in its column.
        width = mono(round(size*self.s)).getlength("M")/self.s
        image = Image.new("RGBA", (round(w*self.s), round((len(shown)*height+2*pad)*self.s)), (0, 0, 0, 0))
        g = ImageDraw.Draw(image)
        f = mono(round(size*self.s))
        gutter = pad + (digits+2)*width
        for i in range(len(shown)):
            g.text((round(pad*self.s), round((pad+i*height+height/2)*self.s)), str(first+i).rjust(digits),
                   font=f, fill="#4b6a85", anchor="lm")
        for line, col, piece, kind in tokens(spec["lines"], spec["file"].endswith(".py")):
            if first <= line <= last and piece:
                col -= indent
                if col < 0:
                    piece, col = piece[-col:], 0
                g.text((round((gutter+col*width)*self.s), round((pad+(line-first)*height+height/2)*self.s)),
                       piece, font=f, fill=CODE[kind], anchor="lm")
        found = dict(image=image, size=size, height=height, visible=visible, count=len(shown), first=first,
                     header=header, pad=pad, file=spec["file"])
        self.layers[key] = found
        return found

    def focus(self, shot, sec):
        """Highlighted line ranges now, the ones before, and when they changed."""
        if "window" in shot:
            marks = self.doc["code"][shot["view"]["code"]]["marks"]
            _, event, _, before = self.moment(shot, sec)
            if event is None:
                return [], [], 0.
            previous, since = before
            return marks.get(event[0], []), marks.get(previous[0], []) if previous else [], since
        if shot.get("focus"):
            cues = shot["cues"]
            k = max((i for i, c in enumerate(cues) if c["start"] <= sec), default=-1)
            if k < 0:
                return [], [], 0.
            return shot["focus"][k], shot["focus"][k-1] if k else [], cues[k]["start"]
        return [], [], 0.

    def code(self, image, g, shot, rect, sec):
        x, y, w, h = rect
        found = self.layer(shot, rect)
        height, pad, header, first = found["height"], found["pad"], found["header"], found["first"]
        g.rounded_rectangle(self.box(x, y, x+w, y+h), round(18*self.s), rgb("#0a1624", 238), rgb("#1f3a52"), max(1, round(2*self.s)))
        g.line([self.pt(x, y+header), self.pt(x+w, y+header)], rgb("#1f3a52"), max(1, round(2*self.s)))
        for k, color in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
            cx = x+28+k*22
            g.ellipse(self.box(cx-6, y+header/2-6, cx+6, y+header/2+6), rgb(color, 170))
        self.text(g, x+104, y+header/2, found["file"], 21, MUTE, face=lambda n: mono(n))
        self.text(g, x+w-24, y+header/2, LANGUAGES.get(Path(found["file"]).suffix, ""), 18, "#6f8aa3", 800, "rm")
        now, before, since = self.focus(shot, sec)
        u = ease((sec-since)/.3)
        visible, count = found["visible"], found["count"]

        def scroll(ranges):
            if not ranges or count <= visible:
                return 0.
            middle = (min(a for a, _ in ranges)+max(b for _, b in ranges))/2 - first
            return float(min(max(0, middle+.5-visible/2), count-visible))
        offset = scroll(before) + (scroll(now)-scroll(before))*ease((sec-since)/.45) if now else scroll(before) if before else 0.
        top = y+header+pad

        def place(a, b):
            return top+(a-first-offset)*height-3, top+(b-first+1-offset)*height+3
        bars = []
        if now:
            if len(now) == 1 and len(before) == 1:
                (a0, a1), (b0, b1) = place(*before[0]), place(*now[0])
                bars = [(a0+(b0-a0)*u, a1+(b1-a1)*u, 1.)]
            else:
                bars = [(*place(a, b), u if before != now else 1.) for a, b in now]
        clip = y+header+4, y+h-6
        for a, b, alpha in bars:
            a, b = max(a, clip[0]), min(b, clip[1])
            if b > a:
                g.rounded_rectangle(self.box(x+10, a, x+w-10, b), round(8*self.s), rgb(self.accent, round(46*alpha)))
                g.rectangle(self.box(x+10, a, x+15, b), rgb(self.accent, round(255*alpha)))
        layer = found["image"]
        cut = round((offset*height)*self.s)
        view = layer.crop((0, cut, layer.width, cut+round((h-header-6)*self.s)))
        image.paste(view, self.pt(x, y+header), view)
        if bars:
            # Dim the lines outside the highlight so the eye lands on it.
            shade = rgb("#0a1624", round(150*bars[0][2]))
            a, b = min(r[0] for r in bars), max(r[1] for r in bars)
            if a > clip[0]:
                g.rectangle(self.box(x+16, clip[0], x+w-10, max(clip[0], a)), shade)
            if b < clip[1]:
                g.rectangle(self.box(x+16, min(clip[1], b), x+w-10, clip[1]), shade)
        # Lines cut by the panel edges fade out, as in an editor that scrolls.
        n = round(38*self.s)
        left, right = round((x+12)*self.s), round((x+w-12)*self.s)
        if offset > .01:
            edge = round((y+header+2)*self.s)
            for i in range(n):
                g.line([(left, edge+i), (right, edge+i)], rgb("#0a1624", round(250*(1-i/n)**1.7)))
        if (count-offset)*height+pad > h-header-6:
            edge = round((y+h-5)*self.s)
            for i in range(n):
                g.line([(left, edge-i), (right, edge-i)], rgb("#0a1624", round(250*(1-i/n)**1.7)))

    # Grid panel

    def grid(self, g, shot, rect, sec):
        view = shot["view"]
        rows = self.doc["grids"][view["grid"]]
        state, event, p, _ = self.moment(shot, sec)
        play = "play" in view
        x, y, w, h = rect
        top, bottom = (128, 120) if play else (0, 0)
        R, C = len(rows), len(rows[0])
        cell = min((w-60)/C, (h-top-bottom-60)/R, 150)
        gx = x+30+(w-30-C*cell)/2
        gy = y+top+40+(h-top-bottom-40-R*cell)/2
        centre = lambda r, c: (gx+(c+.5)*cell, gy+(r+.5)*cell)
        index = mono(round(20*self.s))
        for c in range(C):
            g.text(self.pt(gx+(c+.5)*cell, gy-22), str(c), font=index, fill="#5f7d96", anchor="mm")
        for r in range(R):
            g.text(self.pt(gx-24, gy+(r+.5)*cell), str(r), font=index, fill="#5f7d96", anchor="mm")
        island = state["island"] if state else {}
        frontier = set(state["frontier"]) if state else set()
        kind, cell_now = (event[0], event[1]) if event else (None, None)
        value_font = mono(round(cell*.34*self.s), True)
        for r in range(R):
            for c in range(C):
                land = rows[r][c] == "1"
                fill = WATER if not land else LAND
                grow = 1.
                if (r, c) in island:
                    color = self.colors[(island[(r, c)]-1) % len(self.colors)]
                    blend = 1.
                    if (r, c) == cell_now and kind in ("found", "push"):
                        blend = ease(p*2.2)
                        grow = .84+.16*ease(p*2.2)
                    fill = mixed(LAND, color, blend)
                    if kind == "done" and event[2] == island[(r, c)]:
                        fill = mixed(fill, "#ffffff", .45*(1-ease(p)))
                inset = cell*.045 + cell*(1-grow)/2
                x0, y0 = gx+c*cell+inset, gy+r*cell+inset
                x1, y1 = gx+(c+1)*cell-inset, gy+(r+1)*cell-inset
                radius = round(cell*.15*self.s)
                g.rounded_rectangle(self.box(x0, y0+5, x1, y1+5), radius, rgb("#02070d", 120))
                g.rounded_rectangle(self.box(x0, y0, x1, y1), radius, fill)
                g.rounded_rectangle(self.box(x0+3, y0+3, x1-3, y0+cell*.18), radius, rgb("#ffffff", 26 if land else 10))
                ink = "#4e7895" if not land else "#6b5420" if (r, c) not in island else "#062430"
                g.text(self.pt((x0+x1)/2, (y0+y1)/2+1), rows[r][c], font=value_font, fill=ink, anchor="mm")
                if (r, c) in frontier:
                    g.rounded_rectangle(self.box(x0+7, y0+7, x1-7, y1-7), max(1, radius-4), None, rgb("#ffffff", 210), max(1, round(3*self.s)))
        if state:
            for n, (r, c) in state["first"].items():
                bx, by = gx+c*cell+cell*.2, gy+r*cell+cell*.2
                g.ellipse(self.box(bx-17, by-17, bx+17, by+17), rgb("#071522", 235), rgb(self.colors[(n-1) % len(self.colors)]), max(1, round(2*self.s)))
                g.text(self.pt(bx, by+1), str(n), font=ui(round(19*self.s), 800), fill=WHITE, anchor="mm")
            if state["current"]:
                r, c = state["current"]
                g.rounded_rectangle(self.box(gx+c*cell-2, gy+r*cell-2, gx+(c+1)*cell+2, gy+(r+1)*cell+2), round(cell*.17*self.s),
                                    None, rgb(WHITE), max(2, round(6*self.s)))
            if state["cursor"] and state["cursor"] != state["current"]:
                r, c = state["cursor"]
                alpha = round(255*ease(p*3)) if kind == "scan" else 255
                g.rounded_rectangle(self.box(gx+c*cell-1, gy+r*cell-1, gx+(c+1)*cell+1, gy+(r+1)*cell+1), round(cell*.17*self.s),
                                    None, rgb(self.accent, alpha), max(2, round(4*self.s)))
            if kind == "found":
                cx, cy = centre(*cell_now)
                spread = cell*(.5+.45*ease(p))
                g.rounded_rectangle(self.box(cx-spread, cy-spread, cx+spread, cy+spread), round(cell*.2*self.s), None,
                                    rgb(self.colors[(event[2]-1) % len(self.colors)], round(255*(1-ease(p)))), max(2, round(5*self.s)))
            if kind == "push" and state["current"]:
                fade = round(255*(1-ease((p-.6)/.4)))
                self.arrow(g, centre(*state["current"]), centre(*cell_now), .3, .3+.32*ease(p*1.8), cell, rgb(WHITE, fade))
        if "neighbors" in view:
            r, c = view["neighbors"]
            cx, cy = centre(r, c)
            g.rounded_rectangle(self.box(gx+c*cell-2, gy+r*cell-2, gx+(c+1)*cell+2, gy+(r+1)*cell+2), round(cell*.17*self.s),
                                None, rgb(WHITE), max(2, round(6*self.s)))
            for dr, dc in DIRS:
                if 0 <= r+dr < R and 0 <= c+dc < C:
                    self.arrow(g, (cx, cy), centre(r+dr, c+dc), .3, .62, cell, rgb(self.accent))
            for dr in (-1, 1):
                for dc in (-1, 1):
                    if 0 <= r+dr < R and 0 <= c+dc < C:
                        # Diagonal cells touch only at a corner: a crossed badge sits on that corner.
                        vx, vy = cx+dc*cell/2, cy+dr*cell/2
                        k, radius = cell*.05, cell*.12
                        g.ellipse(self.box(vx-radius, vy-radius, vx+radius, vy+radius), rgb("#071522", 245), rgb(self.warm),
                                  max(2, round(3*self.s)))
                        for sign in (-1, 1):
                            g.line([self.pt(vx-k, vy-k*sign), self.pt(vx+k, vy+k*sign)], rgb(self.warm), max(2, round(4*self.s)))
        if play:
            self.status(g, shot, state, event, p, rect)

    def arrow(self, g, a, b, start, stop, cell, color):
        """An arrow on the way from cell centre a to b, between two fractions of that way."""
        (ax, ay), (bx, by) = a, b
        length = math.hypot(bx-ax, by-ay) or 1.
        nx, ny = (bx-ax)/length, (by-ay)/length
        sx, sy, ex, ey = ax+(bx-ax)*start, ay+(by-ay)*start, ax+(bx-ax)*stop, ay+(by-ay)*stop
        head = cell*.12
        g.line([self.pt(sx, sy), self.pt(ex, ey)], color, max(2, round(6*self.s)))
        g.polygon([self.pt(ex+nx*head, ey+ny*head), self.pt(ex-ny*head*.8, ey+nx*head*.8),
                   self.pt(ex+ny*head*.8, ey-nx*head*.8)], color)

    def status(self, g, shot, state, event, p, rect):
        x, y, w, h = rect
        count = state["count"] if state else 0
        self.text(g, x+30, y+30, "ADA SAYISI", 21, MUTE, 800)
        pulse = 1+.22*(1-ease(p*1.5)) if event and event[0] == "found" else 1
        color = self.colors[(count-1) % len(self.colors)] if count else WHITE
        self.text(g, x+30, y+92, str(count), round(78*pulse), color, 800)
        g.line([self.pt(x+196, y+14), self.pt(x+196, y+124)], rgb("#284355"), max(1, round(2*self.s)))
        if event:
            self.text(g, x+228, y+30, "ŞU AN", 21, MUTE, 800)
            self.text(g, x+228, y+88, label(event, shot["algo"]), 32, WHITE, 700, limit=w-258)
        box = "KUYRUK" if shot["algo"] == "bfs" else "YIĞIN"
        base = y+h-84
        self.text(g, x+30, base, box + ("  •  önden çıkar" if shot["algo"] == "bfs" else "  •  sondan çıkar"), 21, MUTE, 800)
        chips = state["frontier"] if state else []
        f = mono(round(24*self.s))
        cx = x+30
        if not chips:
            self.text(g, cx, base+48, "boş", 26, "#6f8aa3", 700)
        for i, (r, c) in enumerate(chips):
            label_text = f"({r},{c})"
            width = f.getlength(label_text)/self.s+30
            if cx+width > x+w-20:
                self.text(g, cx, base+48, f"+{len(chips)-i}", 26, MUTE, 800)
                break
            front = i == (0 if shot["algo"] == "bfs" else len(chips)-1)
            color = self.colors[(state["island"][(r, c)]-1) % len(self.colors)]
            g.rounded_rectangle(self.box(cx, base+26, cx+width, base+70), round(10*self.s), rgb("#10283a"),
                                rgb(WHITE if front else color), max(1, round((3 if front else 2)*self.s)))
            g.text(self.pt(cx+width/2, base+48), label_text, font=f, fill=WHITE, anchor="mm")
            cx += width+12

    # Worked examples and cards

    def cases(self, g, cases, rect):
        x, y, w, h = rect
        gap = 28
        width = (w-60-gap*(len(cases)-1))/len(cases)
        for k, case in enumerate(cases):
            left = x+30+k*(width+gap)
            g.rounded_rectangle(self.box(left, y+70, left+width, y+h-70), round(20*self.s), rgb("#0c1d2d", 235),
                                rgb("#244258"), max(1, round(2*self.s)))
            self.text(g, left+width/2, y+118, case["label"], 30, WHITE, 800, "mm", limit=width-40)
            rows = self.doc["grids"][case["grid"]]
            literal = "[" + ", ".join("[" + ", ".join(f'"{v}"' for v in row) + "]" for row in rows) + "]"
            if len(literal) > 22:
                literal = f"{len(rows)} × {len(rows[0])}"
            area = (left+30, y+160, width-60, h-420)
            if not rows:
                ax, ay, aw, ah = area
                side = min(aw, ah)*.62
                cx, cy = ax+aw/2, ay+ah/2
                for i in range(0, 8):
                    # A dashed square: the matrix with no cells.
                    t0, t1 = i/8, (i+.55)/8
                    for (sx, sy), (ex, ey) in [((cx-side/2, cy-side/2), (cx+side/2, cy-side/2)), ((cx+side/2, cy-side/2), (cx+side/2, cy+side/2)),
                                               ((cx+side/2, cy+side/2), (cx-side/2, cy+side/2)), ((cx-side/2, cy+side/2), (cx-side/2, cy-side/2))]:
                        g.line([self.pt(sx+(ex-sx)*t0, sy+(ey-sy)*t0), self.pt(sx+(ex-sx)*t1, sy+(ey-sy)*t1)], rgb("#527080"), max(2, round(3*self.s)))
            else:
                ax, ay, aw, ah = area
                R, C = len(rows), len(rows[0])
                cell = min(aw/C, ah/R, 120)
                gx, gy = ax+(aw-C*cell)/2, ay+(ah-R*cell)/2
                f = mono(round(cell*.36*self.s), True)
                for r in range(R):
                    for c in range(C):
                        land = rows[r][c] == "1"
                        x0, y0 = gx+c*cell+cell*.05, gy+r*cell+cell*.05
                        g.rounded_rectangle(self.box(x0, y0, x0+cell*.9, y0+cell*.9), round(cell*.15*self.s), self.accent if land else WATER)
                        g.text(self.pt(x0+cell*.45, y0+cell*.45), rows[r][c], font=f, fill="#062430" if land else "#4e7895", anchor="mm")
            self.text(g, left+width/2, y+h-220, "grid = " + literal, 24, SOFT, anchor="mm", limit=width-40, face=lambda n: mono(n))
            self.text(g, left+width/2, y+h-140, "→  " + str(case["result"]), 52, self.accent, 800, "mm", limit=width-40)

    def cards(self, g, cards, rect):
        x, y, w, h = rect
        gap = 30
        width = (w-60-gap*(len(cards)-1))/len(cards)
        for k, card in enumerate(cards):
            left = x+30+k*(width+gap)
            top, bottom = y+150, y+h-150
            g.rounded_rectangle(self.box(left, top, left+width, bottom), round(22*self.s), rgb("#0c1d2d", 235),
                                rgb("#244258"), max(1, round(2*self.s)))
            g.rectangle(self.box(left+30, top+40, left+80, top+46), self.accent)
            self.text(g, left+30, top+86, card["label"].upper(), 24, self.accent, 800, limit=width-60)
            self.text(g, left+30, top+190, card["value"], 70, WHITE, limit=width-60, face=lambda n: mono(n, True))
            if card.get("note"):
                f = ui(round(28*self.s), 650)
                for i, line in enumerate(wrap(card["note"], f, (width-60)*self.s)[:3]):
                    self.text(g, left+30, top+290+i*42, line, 28, SOFT, 650, limit=width-60)

    # Cover

    def cover(self):
        shot = self.doc["shots"][0]
        image = self.backdrop("stage").copy()
        g = ImageDraw.Draw(image, "RGBA")
        board = next((s for s in self.doc["shots"] if s["view"].get("grid") and self.doc["grids"][s["view"]["grid"]]), None)
        if board:
            rows = self.doc["grids"][board["view"]["grid"]]
            final = dict(board, view={"grid": board["view"]["grid"]}, final=replay(traverse(rows, "bfs"))[-1])
            final.pop("window", None)
            self.grid(g, final, STAGE, 0.)
        elif self.static(shot) and not shot["view"].get("code"):
            # No grid in the episode: the first shot's cards or cases.
            self.stage(image, g, shot, 0.)
        self.text(g, 78, 214, shot["section"]+"   /   "+self.doc["edition"], 31, self.accent, 800)
        for i, line in enumerate(shot["title"].splitlines()):
            self.text(g, 70, 380+i*155, line, 133, WHITE if i == 0 else self.accent, 800, limit=645)
        if shot["lines"]:
            self.text(g, 78, 738, "   •   ".join(shot["lines"][:3]), 35, WHITE, 750, limit=610)
        g.rectangle([self.pt(78, 965), self.pt(1840, 974)], self.accent)
        return image


def excerpt(doc, shot, limit=850):
    """The lines a shot shows, dedented and cut on a whole line, for the editor's code scene."""
    if "code" not in shot["view"]:
        return ""
    first, last = shot["excerpt"]
    lines = doc["code"][shot["view"]["code"]]["lines"][first-1:last]
    indent = min((len(line)-len(line.lstrip(" ")) for line in lines if line.strip()), default=0)
    out = []
    for line in lines:
        if len("\n".join(out+[line[indent:]])) > limit:
            break
        out.append(line[indent:])
    return "\n".join(out)


def handoff(doc, out):
    fps = doc["render"]["fps"]
    scenes, chapters, notes = [], [], []
    for i, shot in enumerate(doc["shots"], 1):
        name = shot["title"].replace("\n", " ")
        sec = shot["start"]//fps
        chapters.append(f"{sec//60:02d}:{sec % 60:02d} {name}")
        notes.append(f"## {i:02d} • {name}\n")
        notes.extend("- "+line for line in shot["lines"])
        notes.append("\n"+" ".join(c[0] for c in shot["captions"])+"\n")
        notes.extend("- "+doc["sources"][k] for k in shot["refs"])
        notes.append("")
        scenes.append(dict(tip="code", baslik=name, etiket=shot["section"], sure=shot["frames"]/fps,
                           metin="  •  ".join(shot["lines"])[:176], speech=" ".join(c["text"] for c in shot["cues"])[:380],
                           code=excerpt(doc, shot), result="", kaynak=doc["subject"], enhance=False))
    project(doc, scenes, chapters, notes, out)


def proofs(design, out):
    shots = design.doc["shots"]
    sheet = Image.new("RGB", (1440, 270*((len(shots)+2)//3)), "#08111e")
    for i, shot in enumerate(shots):
        image = design.frame(i, int(.83*(shot["frames"]-1)))
        sheet.paste(image.resize((480, 270), Image.Resampling.LANCZOS), (i % 3*480, i//3*270))
    sheet.save(out/"plan.jpg", quality=94)
    design.cover().resize((1280, 720), Image.Resampling.LANCZOS).save(out/"kapak.jpg", quality=95)


def is_coding(path):
    try:
        data = read(Path(path))
    except (OSError, ValueError, yaml.YAMLError):
        return False
    return isinstance(data, dict) and data.get("kind") == KIND
