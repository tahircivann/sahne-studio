"""Editable Studio handoff, cue sheet, chapter list and source manifest."""
import base64
import json
import yaml
from .geometry import obj_text


class StudioDumper(yaml.SafeDumper):
    def ignore_aliases(self,data):
        return True


def string(dumper,value):
    return dumper.represent_scalar("tag:yaml.org,2002:str",value,style="|" if "\n" in value else None)


StudioDumper.add_representer(str,string)


def handoff(doc,parts,out):
    fps = doc["render"]["fps"]
    assets,scenes,chapters,notes = {},[],[],[]
    for i,shot in enumerate(doc["shots"],1):
        visible = tuple(sorted(shot["show"]))
        if visible not in assets:
            assets[visible] = obj_text(parts,visible)
        name = shot["title"].replace("\n"," ")
        sec = shot["start"]//fps
        chapters.append(f"{sec//60:02d}:{sec%60:02d} {name}")
        notes.append(f"## {i:02d} • {name}\n")
        notes.extend("- "+line for line in shot["lines"])
        notes.append("\n"+" ".join(c[0] for c in shot["captions"])+"\n")
        notes.extend("- "+doc["sources"][k] for k in shot["refs"])
        notes.append("")
        yaw,pitch = shot["camera"][0][:2]
        scene = dict(tip="model",obj=assets[visible],baslik=name,etiket=shot["section"],
                     sure=shot["frames"]/fps,metin="  •  ".join(shot["lines"])[:176],
                     speech=" ".join(c["text"] for c in shot["cues"])[:380],
                     hareket="turn",aci=round((yaw+180)%360-180),
                     egim=max(-70,min(80,round(pitch))),
                     donus=max(-360,min(360,round(shot["camera"][-1][0]-yaw))),
                     kaynak=doc["subject"]+"  •  Temsili model",enhance=False)
        scenes.append(scene)
    (out/"model.obj").write_text(assets[tuple(sorted(doc["shots"][0]["show"]))],encoding="utf-8")
    if doc.get("catalog"):
        # Catalog versions never change, so this list is enough to redraw the same model later.
        rows = [f"{key}  {count}×  {digest}" for key,(count,digest) in sorted(doc["catalog"].items())]
        (out/"katalog.txt").write_text("# Bu bölümün kullandığı katalog parçaları\n"+"\n".join(rows)+"\n",encoding="utf-8")
    project(doc,scenes,chapters,notes,out)


def project(doc,scenes,chapters,notes,out):
    """Chapter list, shot plan and the Studio project, shared by 3D lessons and coding videos."""
    fps = doc["render"]["fps"]
    (out/"bolumler.txt").write_text("\n".join(chapters)+"\n",encoding="utf-8")
    (out/"cekim-plani.md").write_text("# "+doc["title"]+"\n\n"+"\n".join(notes),encoding="utf-8")
    opts = doc["audio"]
    meta = dict(brand=doc["brand"],title=doc["title"],ratio="land",color="deniz",
                music="tema" if opts.get("music",0) else "none",volume=round(100*opts.get("music",0)),
                captions=True,duck=True,progress=True,fade=True)
    render = dict(resolution=doc["render"]["height"],fps=60 if fps==60 else 30)
    plain = dict(version=1,project=meta,render=render,scenes=scenes)
    recipe = yaml.dump(plain,Dumper=StudioDumper,allow_unicode=True,sort_keys=False,width=100)
    if len(recipe)<=4500000 and len(recipe.encode())<=5000000:
        (out/"studio.yaml").write_text(recipe,encoding="utf-8")
    else:
        print("Studio YAML boyut sınırı aşıldı. Proje için proje.sahne dosyasını kullan.")
    if opts["mode"]!="silent":
        for scene,shot in zip(scenes,doc["shots"]):
            scene["cues"] = shot["cues"]
            scene["voice"] = "data:audio/wav;base64,"+base64.b64encode(shot["wav"]).decode()
    data = dict(version=2,**meta,render=render,scenes=scenes)
    (out/"proje.sahne").write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")


def proofs(design,out):
    from PIL import Image,ImageDraw
    from .render import WHITE
    shots = design.doc["shots"]
    sheet = Image.new("RGB",(1440,270*((len(shots)+2)//3)),"#08111e")
    for i,shot in enumerate(shots):
        image = design.frame(i,int(.83*(shot["frames"]-1)))
        sheet.paste(image.resize((480,270),Image.Resampling.LANCZOS),(i%3*480,i//3*270))
    sheet.save(out/"plan.jpg",quality=94)
    # Cover deliberately uses a single rigid assembly from the opening shot.
    shot = shots[0]
    cover = design.bg.copy()
    mesh,_ = design.stage.draw(shot,.52,0)
    cover.paste(mesh,design.pt(744,107),mesh)
    g = ImageDraw.Draw(cover)
    design.text(g,78,214,shot["section"]+"   /   "+design.doc["edition"],31,design.accent,800)
    words = shot["title"].splitlines()
    for i,line in enumerate(words):
        design.text(g,70,380+i*155,line,133,WHITE if i==0 else design.accent,800,limit=645)
    design.text(g,78,738,"   •   ".join(shot["lines"][:3]),35,WHITE,750,limit=610)
    g.rectangle([design.pt(78,965),design.pt(1840,974)],design.accent)
    cover.resize((1280,720),Image.Resampling.LANCZOS).save(out/"kapak.jpg",quality=95)
