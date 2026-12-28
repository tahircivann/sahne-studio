"""Checks of kind: sinema that need neither Blender nor a voice."""
import ast
from pathlib import Path
import tempfile
import unittest

import yaml

from tools.lesson import coding, sinema
from tools.lesson.publish import metadata
from tools.lesson.shorts import region

ROOT = Path(__file__).resolve().parents[1]
EPISODE = ROOT/"examples"/"yapay-zeka-2027"/"bolum.yaml"


def timed(doc):
    at = 0
    for shot in doc["shots"]:
        shot.update(start=at, frames=240, cues=[dict(start=.3, end=5, text=shot["captions"][0][0])])
        at += 240
    doc["frames"] = at
    return doc


class Sinema(unittest.TestCase):
    def test_example(self):
        doc = sinema.load(EPISODE)
        self.assertTrue(sinema.is_sinema(EPISODE))
        self.assertFalse(coding.is_coding(EPISODE))
        for shot in doc["shots"]:
            self.assertTrue(shot["refs"], shot["id"]+" kaynaksız")
        ast.parse(doc["scenes"].read_text(encoding="utf-8"))

    def test_publication(self):
        data = metadata(timed(sinema.load(EPISODE)), EPISODE.parent)
        self.assertEqual(len(data["scenes"]), 9)
        self.assertEqual([s["shots"] for s in data["shorts"]], [["giris", "dugun"], ["robotlar"], ["doktor"]])
        for url in sinema.load(EPISODE)["sources"].values():
            self.assertIn(url, data["footer"])

    def test_bad_recipes(self):
        good = yaml.safe_load(EPISODE.read_text(encoding="utf-8"))
        for change in (lambda d: d["shots"][0].update(scene="yok"), lambda d: d["shots"][0].update(refs=["yok"]),
                       lambda d: d["shots"][1].update(id="giris"), lambda d: d.update(scenes="../../studio.py"),
                       lambda d: d["shots"][0].update(region=[1000, 0, 1000, 1080])):
            doc = yaml.safe_load(yaml.safe_dump(good, allow_unicode=True))
            change(doc)
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp)/"sahneler.py").write_text((EPISODE.parent/"sahneler.py").read_text(encoding="utf-8"), encoding="utf-8")
                path = Path(tmp)/"bolum.yaml"
                path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
                with self.assertRaises(ValueError):
                    sinema.load(path)

    def test_overlay_and_sound(self):
        doc = timed(sinema.load(EPISODE))
        layers = sinema.Overlay(doc)
        shot = doc["shots"][0]
        self.assertEqual(layers.key(shot, 1.)[0], shot["cues"][0]["text"])
        self.assertEqual(layers.key(shot, 8.), ("", 0))
        self.assertEqual(layers.layer(shot, "Deneme", 1).size, (1920, 1080))
        self.assertEqual(len(sinema.effects(doc)), doc["frames"]*1000)

    def test_short_region(self):
        self.assertEqual(region({"region": [0, 0, 1920, 1080]}), [0, 0, 1920, 1080])
        self.assertEqual(region({}), (744, 107, 1112, 802))


if __name__ == "__main__":
    unittest.main()
