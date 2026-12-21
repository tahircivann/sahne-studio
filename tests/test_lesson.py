import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    import numpy as np
    import yaml
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson import load
from tools.lesson.audio import plan, wav_bytes, RATE
from tools.lesson.export import handoff
from tools.lesson.geometry import obj_text, assemble

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT/"examples"/"esp32"/"bolum.yaml"
START = ROOT/"examples"/"ders-sablonu"/"bolum.yaml"


class LessonTest(unittest.TestCase):
    def test_assignment(self):
        doc,parts,anchors = load(DEMO)
        expected = {"M1":("B",1,-1),"M2":("A",1,1),"M3":("B",-1,1),"M4":("A",-1,-1)}
        for key,(group,x,z) in expected.items():
            label,xyz = anchors[key]
            self.assertEqual((label,np.sign(xyz[0]),np.sign(xyz[2])),(group,x,z))
            spin = {p.spin for p in parts if p.group==label}
            self.assertEqual(spin,{-1} if label=="A" else {1})
        scenes = {s["id"]:s for s in doc["shots"]}
        for key in ["lehim","yazilim","yukleme","baglanti"]:
            self.assertFalse({"A","B"}.intersection(scenes[key]["show"]))
        self.assertNotIn("bagli",scenes["yon"]["show"])
        self.assertEqual({l["target"]:l["arrow"] for l in scenes["yon"]["labels"]},
                         {"M4":"cw","M2":"cw","M1":"ccw","M3":"ccw"})
        for show in {tuple(s["show"]) for s in scenes.values()}:
            obj = obj_text(parts,show)
            self.assertLessEqual(obj.count("\nf "),45000)
            self.assertLessEqual(obj.count("\no "),64)
            self.assertTrue(obj.startswith("# Sahne"))

    def test_duplicate_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"bolum.yaml"
            file.write_text("version: 1\nversion: 2",encoding="utf-8")
            with self.assertRaises(ValueError):
                load(file)
            file.write_text(START.read_text(encoding="utf-8").replace("parcalar.yaml","../parcalar.yaml"),encoding="utf-8")
            with self.assertRaises(ValueError):
                load(file)
            with self.assertRaises(ValueError):
                assemble(dict(assembly=[{"use":"a"}],library={"a":[{"use":"a"}]},palette={}))

    def test_silent_and_recorded(self):
        with tempfile.TemporaryDirectory() as tmp, patch("tools.lesson.audio.synthesize",side_effect=AssertionError):
            folder = Path(tmp)
            doc,parts,_ = load(START)
            plan(doc,folder,folder)
            self.assertEqual(sum(s["frames"] for s in doc["shots"]),doc["frames"])
            silent = doc["frames"]
            (folder/"takes").mkdir()
            wave = wav_bytes(.25*np.sin(440*2*np.pi*np.arange(4*RATE)/RATE))
            doc["audio"]["mode"]="takes"
            for s in doc["shots"]:
                for i in range(len(s["captions"])):
                    (folder/"takes"/f'{s["id"]}-{i+1:02d}.wav').write_bytes(wave)
            plan(doc,folder,folder)
            self.assertGreater(doc["frames"],silent)
            handoff(doc,parts,folder)
            project=json.loads((folder/"proje.sahne").read_text(encoding="utf-8"))
            for s in project["scenes"]:
                self.assertTrue(s["voice"].startswith("data:audio/wav;base64,"))
                self.assertLess(s["cues"][-1]["end"],s["sure"])
                self.assertIn("usemtl sahne_",s["obj"])
            self.assertTrue((folder/"studio.yaml").is_file())
