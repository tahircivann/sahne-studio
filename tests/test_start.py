import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import numpy
    import yaml
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson import load, read
from tools.lesson.start import EXAMPLES, start

FORM = EXAMPLES / "ders-sablonu" / "yeni.yaml"


class StartTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "episodes"

    def run_form(self, data):
        file = self.root.parent / "form.yaml"
        file.write_text(yaml.safe_dump(data,allow_unicode=True),encoding="utf-8")
        return start(file,self.root)

    @patch("http.client.HTTPConnection",side_effect=AssertionError)
    def test_self_contained_offline(self, connection):
        data = read(FORM)
        out = start(FORM,self.root)
        doc, _, _ = load(out / "bolum.yaml")
        self.assertEqual(doc["audio"],dict(mode="silent",language="tr"))
        self.assertEqual([s["captions"][0][0] for s in doc["shots"]],
                         [data[k] for k in ("question","stop","answer")])
        self.assertEqual(read(out / "anlatim.yaml")["shot"],"giris")
        self.assertIn("25 sn",(out / "kontrol.txt").read_text(encoding="utf-8"))
        before = {p.name:p.read_bytes() for p in out.iterdir()}
        self.assertNotIn("ESP32",str(before))
        self.assertNotIn("voicebox",str(before))
        with self.assertRaises(ValueError):
            start(FORM,self.root)
        self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},before)
        connection.assert_not_called()

    def test_alternate_geometry(self):
        data = dict(read(FORM),template="esp32",product="Kart",language="pl")
        doc,parts,_ = load(self.run_form(data) / "bolum.yaml")
        self.assertEqual(len(parts),205)
        self.assertEqual(doc["shots"][0]["section"],"PYTANIE")
        self.assertEqual(doc["sources"],data["sources"])
        self.assertNotIn("code",doc["shots"][1])

    def test_fail_without_writing(self):
        missing = read(FORM)
        del missing["stop"]
        for invalid in [missing,dict(read(FORM),id="../outside"),dict(read(FORM),template="../"),
                        dict(read(FORM),parts=[]),dict(read(FORM),sources={"x":"https://user@example.com"}),
                        dict(read(FORM),target_seconds=0),dict(read(FORM),profile="other")]:
            with self.assertRaises(ValueError):
                self.run_form(invalid)
            self.assertFalse(self.root.exists())
