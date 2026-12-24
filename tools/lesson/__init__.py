"""Sahne • Offline assembly lessons."""
import math
from pathlib import Path
import re
import yaml
from .geometry import Catalog, assemble, vec
from .shots import Scene, camera, explode, framing, move, place


class RecipeLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("YAML başvuruları yerine library/use kullan")
        return super().compose_node(parent,index)

    def construct_mapping(self,node,deep=False):
        result = super().construct_mapping(node,deep)
        if len(result)!=len(node.value):
            raise ValueError(f"{node.start_mark.line+1}. satırda yinelenen anahtar")
        return result


def read(path):
    if path.stat().st_size>1000000:
        raise ValueError("YAML sınırı 1 MB")
    return yaml.load(path.read_text(encoding="utf-8"),Loader=RecipeLoader)


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def number(n,lo,hi):
    return type(n) in (float,int) and math.isfinite(n) and lo<=n<=hi


def text(value,maxlen):
    return isinstance(value,str) and 0<len(value.strip())<=maxlen


def fields(row,allowed,name):
    require(isinstance(row,dict),name+" alanları eksik")
    bad = set(row)-set(allowed.split())
    require(not bad,f"{name} tanınmayan alanlar {bad}")


def check_render(r, allowed="fps height accent highlight footer background grid reveal"):
    fields(r,allowed,"render")
    require(r["fps"] in (24,25,30,60) and type(r["fps"]) is int and r["height"] in (720,1080),"Kare hızı veya boyut hatalı")
    for k in ("accent","highlight"):
        require(re.fullmatch("#[0-9a-fA-F]{6}",r[k]),k)
    require("footer" not in r or (text(r["footer"],60) and r["footer"].isprintable()),"render footer en fazla 60 karakter")
    require("background" not in r or (isinstance(r["background"],list) and len(r["background"])==2 and
            all(isinstance(c,str) and re.fullmatch("#[0-9a-fA-F]{6}",c) for c in r["background"])),
            "render background iki renk ister: [taban, ışık]")
    require(type(r.get("grid",True)) is bool and number(r.get("reveal",.55),0,5),"render grid true/false, reveal 0–5 sn")


def check_audio(a):
    fields(a,"mode language speed gap music voicebox","audio")
    require(a["mode"] in ("espeak","takes","silent","voicebox"),"Ses modu hatalı")
    if a["mode"]=="voicebox" or "voicebox" in a:
        from .voicebox import settings
        settings(a.get("voicebox",{}))
    require(a.get("language","tr") in ("tr","pl") and type(a.get("speed",157)) is int
            and number(a.get("speed",157),100,220),"Ses dili veya hız hatalı")
    require(number(a.get("gap",.23),0,2) and number(a.get("music",0),0,1),"Ses boşluğu veya müzik seviyesi hatalı")


def check_captions(doc,s,name):
    require(isinstance(s.get("captions"),list) and 1<=len(s["captions"])<=12 and all(isinstance(cap,list) and 1<=len(cap)<=2
            and text(cap[0],104) and text(cap[-1],180) for cap in s["captions"]),name+" altyazı")
    require(isinstance(s.get("refs"),list) and s["refs"] and all(isinstance(k,str) and str(doc["sources"].get(k,"")).startswith("https://")
            for k in s["refs"]),name+" kaynak")


def load(path):
    path = Path(path).resolve()
    doc = read(path)
    fields(doc,"version title brand series edition subject model render audio sources stages shots","Bölüm")
    require(doc["version"]==1,"version 1 gerekli")
    for k,n in [("title",64),("brand",10),("series",44),("edition",5),("subject",48)]:
        require(text(doc[k],n),k)
    folder = path.parent
    file = (folder/doc["model"]).resolve()
    require(file.is_relative_to(folder) and file.suffix in [".yaml",".yml"],"Model aynı proje dizininde olmalı")
    model = read(file)
    fields(model,"unit palette assembly library","Model")
    catalog = Catalog()
    parts,groups,anchors = assemble(model,catalog)
    # Derived data for the tools. review.py writes drafts from the raw YAML, not from this.
    doc["catalog"] = catalog.used
    check_render(doc["render"])
    check_audio(doc["audio"])
    require(isinstance(doc["shots"],list) and 1<=len(doc["shots"])<=80,"1–80 sahne gir")
    scene = Scene(parts,anchors)
    warnings = []
    ids = set()
    for s in doc["shots"]:
        fields(s,"id section title lines note stage camera shifts moves explode spin labels code orientation captions refs","Sahne")
        name = s["id"]
        require(re.fullmatch(r"[a-z0-9_-]{1,36}",name) and name not in ids, f"Sahne kimliği hatalı veya yinelenmiş: {name}")
        ids.add(name)
        require(text(s["title"],55) and len(s["title"].splitlines())<=2 and text(s["section"],32),name+" başlık")
        require(isinstance(s["lines"],list) and 1<=len(s["lines"])<=5 and all(text(x,45) for x in s["lines"]),name+" liste")
        if "code" in s:
            require(1<=len(s["code"])<=4 and len(s["lines"])<=3 and not s.get("note")
                    and all(text(x,55) for x in s["code"]),name+" komut paneli")
        if "note" in s:
            require(text(s["note"],60),name+" not")
        stage = s["stage"]
        show = doc["stages"][stage] if isinstance(stage,str) else stage
        require(isinstance(show,list) and show and set(show)<=groups,name+" görünür grup hatası")
        s["show"] = show
        if "explode" in s:
            # Written shifts win over the computed ones.
            s["shifts"] = {**explode(scene,s,s["explode"],name),**s.get("shifts",{})}
        require(isinstance(s.get("shifts",{}),dict) and isinstance(s.get("moves",{}),dict),name+" shifts ve moves sözlük olmalı")
        if "moves" in s:
            s["moves"] = {k:move(scene,k,m,name) for k,m in s["moves"].items()}
        require(number(s.get("spin",0),-2,2),name+" spin")
        require(not set(s.get("shifts",{})).intersection(s.get("moves",{})),name+" çakışan hareket")
        for k,pos in s.get("shifts",{}).items():
            require(k in show,name+" gizli grup")
            vec(pos)
        for k,m in s.get("moves",{}).items():
            fields(m,"from to interval",name)
            require(("from" in m)!=("to" in m),name+" hareket için from veya to yaz")
            x,y = m["interval"]
            require(k in show and 0<=x<y<=1,name+" hareket aralığı")
            vec(m.get("from",m.get("to")))
        if isinstance(s["camera"],(str,dict)):
            s["preset"] = s["camera"]
            s["camera"] = camera(scene,s,s["camera"],name)
        require(isinstance(s["camera"],list) and len(s["camera"]) in [1,2],name+" kamera sayısı")
        for cam in s["camera"]:
            require(isinstance(cam,list) and len(cam)==6 and number(cam[0],-720,720) and number(cam[1],-90,90)
                    and number(cam[2],.01,10000),name+" kamera değerleri")
            vec(cam[3:])
        require(isinstance(s.get("labels",[]),list),name+" labels liste olmalı")
        for label in s.get("labels",[]):
            fields(label,"target group at text color after arrow",name)
            target = label["target"]
            if isinstance(target,str):
                require(target in anchors and anchors[target][0] in show,name+" görünmeyen işaret: "+target)
            else:
                vec(target)
                require("group" not in label or label["group"] in show,name+" etiket grubu")
            require(text(label["text"],19) and number(label.get("after",0),0,1),name+" etiket metni")
        place(scene,s)
        for label in s.get("labels",[]):
            x,y = label["at"]
            require(number(x,810,1790) and number(y,140,875),name+" etiket konumu")
            require(label.get("arrow") in (None,"cw","ccw") and label.get("color","accent") in ("accent","highlight"),name+" etiket biçimi")
        check_captions(doc,s,name)
        warnings.extend(framing(scene,s,name))
    doc["warnings"] = warnings
    return doc,parts,anchors
