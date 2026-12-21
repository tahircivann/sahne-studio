"""Build the public drone template entirely from geometry and written captions."""
import json
from pathlib import Path
import tempfile

from . import load
from .audio import plan
from .export import handoff
from .geometry import obj_text

ROOT = Path(__file__).resolve().parents[2]


def fragment(parts,group):
    # Negative OBJ indices stay relative to the vertices defined in this group,
    # so the browser can concatenate visible fragments in any order.
    lines = []
    count = 0
    for line in obj_text(parts,{group}).splitlines():
        if line.startswith("v "):
            count+=1
        if line.startswith("f "):
            line = "f "+" ".join(str(int(i)-count-1) for i in line.split()[1:])
        lines.append(line)
    return "\n".join(lines)+"\n"


def public_template():
    folder = ROOT/"examples"/"esp32"
    doc,parts,_ = load(folder/"bolum.yaml")
    doc["audio"]["mode"]="silent"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        plan(doc,folder,out)
        handoff(doc,parts,out)
        project = json.loads((out/"proje.sahne").read_text(encoding="utf-8"))
    for scene,shot in zip(project["scenes"],doc["shots"]):
        del scene["obj"]
        scene["groups"]=shot["show"]
    pieces = {g:fragment(parts,g) for g in sorted({p.group for p in parts})}
    return {"project":project,"pieces":pieces}


if __name__=="__main__":
    data = public_template()
    (ROOT/"web"/"esp32.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
