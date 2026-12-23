"""Build the standalone WebM editor from the same assets as the MP4 editor."""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def text(name):
    return (WEB / name).read_text(encoding="utf-8")


def encoded(name):
    return base64.b64encode((WEB / name).read_bytes()).decode("ascii")


def build():
    style = text("style.css").replace(
        "url(manrope.ttf)", f"url(data:font/ttf;base64,{encoded('manrope.ttf')})"
    )
    assets = {
        "esp32-yayin.json": json.loads(text("esp32-yayin.json")),
        "yayin": text("yayin.html"),
        "poster": "data:image/jpeg;base64," + encoded("esp32-preview.jpg"),
        "esp32.json": json.loads(text("esp32.json")),
        "polski.json": json.loads(text("polski.json")),
        "blender.sahne": json.loads(text("blender.sahne")),
        "recipe": text("studio.yaml"),
        "yamlLicense": text("jsyaml.LICENSE.txt"),
        "land": json.loads(text("land.json")),
        "theme": "data:audio/mpeg;base64," + encoded("tema.mp3"),
        "fontLicense": text("OFL.txt"),
        "mapCredit": "Natural Earth, public domain",
    }
    doc = text("index.html")
    css = '<link rel="stylesheet" href="style.css">'
    scripts = re.findall(r'<script src="([a-z0-9_]+[.]js)"></script>', doc)
    tags = "".join(f'<script src="{name}"></script>' for name in scripts)
    if not scripts or css not in doc or tags not in doc:
        raise ValueError("Check stylesheet and script tags in web/index.html")
    embedded = "<script>window.pack=" + json.dumps(assets).replace("<", "\\u003c") + "</script>"
    embedded += "".join(f"<script>{text(name)}</script>" for name in scripts)
    return doc.replace(css, f"<style>{style}</style>").replace(tags, embedded)


if __name__ == "__main__":
    target = ROOT / "Sahne-3D.html"
    target.write_bytes(build().encode("utf-8"))
    print(target)
