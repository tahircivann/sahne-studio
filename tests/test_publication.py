import json
from pathlib import Path
import tempfile
import unittest

try:
    import numpy as np
    import yaml
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson import load, read
from tools.lesson.audio import RATE
from tools.lesson.publish import page, public_example, write_page
from tools.lesson.recording import align

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "ders-sablonu"


class PublicationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.doc, _, _ = load(DEMO/"bolum.yaml")
        self.samples = .2 * np.sin(2 * np.pi * 440 * np.arange(12*RATE)/RATE)
        self.timing = read(DEMO/"zaman.yaml")

    def test_audio_timing_and_metadata(self):
        align(self.doc, self.timing, self.samples, self.out)
        self.assertEqual(self.doc["frames"], 288)
        self.assertEqual(self.doc["audio"]["music"], 0)
        self.assertEqual(sum(s["frames"] for s in self.doc["shots"]), 288)
        self.assertEqual((self.out/"altyazi.srt").read_text().count("-->"), 3)
        self.assertIn("00:00:07,500 -->", (self.out/"altyazi.srt").read_text())
        self.doc["audio"]["voicebox"] = {"profile": "SECRET"}
        write_page(self.doc, DEMO, self.out)
        html = (self.out/"YouTube.html").read_text()
        self.assertNotIn("SECRET", html)
        self.assertNotIn("ESP32", html)
        self.assertIn('"duration":12.0', html)
        self.assertIn('"video":"bolum.mp4"', html)
        self.assertNotIn("data:audio", html)

    def test_reject_invalid_timing(self):
        for bad in [{}, dict(self.timing, hizala=[0]), dict(self.timing, denetle=[7,[7.1,14]]),
                    dict(self.timing, hizala=[0,[0,3.8],[3.1,6]]), dict(self.timing, denetle=[1,[2,3]])]:
            with self.assertRaises(ValueError):
                align(self.doc, bad, self.samples, self.out)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_public_example(self):
        data = public_example()
        self.assertEqual(json.loads((ROOT/"web"/"esp32-yayin.json").read_text()), data)
        self.assertEqual(len(data["scenes"]), 13)
        self.assertEqual(data["duration"], 4543/24)
        self.assertEqual(data["scenes"][10][0], 3471/24)
        self.assertNotIn("</script><script>alert", page({"title": "</script><script>alert(1)"}))
        self.assertEqual(data["video"], "ESP32-Dron.mp4")
        self.assertNotIn("voicebox", page(data).lower())

    def test_studio_links_or_embeds_only_rendered_media(self):
        import base64
        from tools.lesson.personal import private_studio
        record = {"video": "bolum.mp4", "cover": "", "srt": "altyazi.srt"}
        (self.out/"proje.sahne").write_text('{"scenes":[]}', encoding="utf-8")
        (self.out/"bolum.mp4").write_bytes(b"movie-test-data")
        (self.out/"altyazi.srt").write_text("1", encoding="utf-8")
        dest = self.out/"Studio-Ozel.html"
        private_studio(self.out, None, record)
        self.assertIn('id="filmPlayer"', dest.read_text())
        self.assertNotIn('id="videoBytes"', dest.read_text())
        private_studio(self.out, None, record, embed=True)
        contents = dest.read_text()
        payload = contents.split('id="videoBytes">', 1)[1].split('</script>', 1)[0]
        self.assertEqual(base64.b64decode(payload), b"movie-test-data")
        with self.assertRaises((ValueError, OSError)):
            private_studio(self.out, None, dict(record, video=str(DEMO/"bolum.yaml")), embed=True)
        self.assertEqual(dest.read_text(), contents)
