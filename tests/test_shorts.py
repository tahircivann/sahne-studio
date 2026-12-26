import http.client
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

try:
    import numpy as np
    from PIL import Image
    import yaml
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson import read
from tools.lesson.audio import ffmpeg
from tools.lesson.shorts import RATE, build, check, own_takes, prepare, retime, video_info
import studio

ROOT = Path(__file__).resolve().parents[1]
DOC = {"shots": [{"id": "giris", "title": "Bu matriste\nkaç ada var?"}, {"id": "fikir", "title": "Fikir", "layout": "split"},
                 {"id": "kod", "title": "Kod"}],
       "render": {"accent": "#48e4d2"}, "brand": "Kanal", "series": "Kodlama"}


def cut(entries, starts=(0, 48, 96), end=144, hashtags=("#Python",)):
    return check(entries, DOC, 24, list(starts), end, list(hashtags))


class ShortsCheckTest(unittest.TestCase):
    def test_times_files_and_texts(self):
        first, second = cut([{"shots": ["giris", "fikir"], "title": "Kaç ada?", "description": "Kısa."},
                             {"shots": "kod", "title": "Kod", "hook": "Tek\nsatır", "cta": ""}])
        self.assertEqual((first["start"], first["duration"], first["file"]), (0, 4, "shorts/01-giris.mp4"))
        self.assertEqual((second["start"], second["duration"], second["file"]), (4, 2, "shorts/02-kod.mp4"))
        self.assertEqual(first["description"], "Kısa.\n\n#Shorts #Python")
        # Without a hook the first shot's title is used, on one line.
        self.assertEqual((first["hook"], first["cta"]), ("Bu matriste kaç ada var?", "Tam çözüm kanalda"))
        self.assertEqual((second["hook"], second["cta"]), ("Tek\nsatır", ""))
        self.assertEqual(cut([{"shots": ["kod"], "title": "x"}], hashtags=["Shorts"])[0]["description"], "#Shorts")

    def test_refuses_bad_entries(self):
        long = "x"*101
        for bad in [{"shots": ["giris", "kod"], "title": "x"}, {"shots": ["fikir", "giris"], "title": "x"},
                    {"shots": ["yok"], "title": "x"}, {"shots": [], "title": "x"}, {"shots": ["kod"]},
                    {"shots": ["kod"], "title": long}, {"shots": ["kod"], "title": "x", "hook": "a\nb\nc"},
                    {"shots": ["kod"], "title": "x", "hook": "y"*49}, {"shots": ["kod"], "title": "x", "cta": "z"*61},
                    {"shots": ["kod"], "title": "x", "music": "a.mp3"}, "kod"]:
            with self.assertRaises(ValueError, msg=bad):
                cut([bad])
        with self.assertRaises(ValueError):
            cut([{"shots": ["giris"], "title": "x"}], starts=(0, 24*181, 24*182), end=24*183)
        with self.assertRaises(ValueError):
            cut({"shots": ["kod"], "title": "x"})

    def test_example_episode(self):
        opts = read(ROOT/"examples"/"kodlama"/"ada-sayisi"/"yayin.yaml")
        ids = [s["id"] for s in yaml.safe_load((ROOT/"examples"/"kodlama"/"ada-sayisi"/"bolum.yaml").read_text())["shots"]]
        for entry in opts["shorts"]:
            shots = [entry["shots"]] if isinstance(entry["shots"], str) else entry["shots"]
            self.assertTrue(all(s in ids for s in shots), shots)


class ShortsBuildTest(unittest.TestCase):
    def test_cuts_a_vertical_short_with_sound_and_captions(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            # A small 16:9 episode: a red first shot, a blue second one, a tone all through.
            subprocess.run([ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "color=red:s=384x216:r=24:d=1",
                            "-f", "lavfi", "-i", "color=blue:s=384x216:r=24:d=1", "-f", "lavfi", "-i", "sine=f=440:d=2",
                            "-filter_complex", "[0][1]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "2:a",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out/"bolum.mp4")], check=True)
            (out/"altyazi.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nİlk cümle\n\n2\n00:00:01,000 --> 00:00:02,000\nİkinci\n",
                                           encoding="utf-8")
            doc = dict(DOC, shots=DOC["shots"][:2])
            shorts = check([{"shots": ["giris", "fikir"], "title": "Kaç ada?"}], doc, 24, [0, 24], 48, [])
            prepare(doc, {"shorts": shorts, "scenes": [[0, "Giriş"], [1, "Fikir"]], "duration": 2})
            made = build(doc, out, shorts, log=lambda _: None)
            self.assertNotIn("voice", shorts[0])
            self.assertEqual(made, [out/"shorts"/"01-giris.mp4"])
            self.assertEqual(video_info(made[0]), (1080, 1920, 24))
            self.assertFalse(list((out/"shorts").glob("*.part.mp4")))
            info = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(made[0])], capture_output=True, text=True).stderr
            self.assertIn("Audio: aac", info)
            frames = []
            for t in (.5, 1.5):
                png = out/f"{t}.png"
                subprocess.run([ffmpeg(), "-v", "error", "-ss", str(t), "-i", str(made[0]), "-frames:v", "1", str(png)], check=True)
                frames.append(Image.open(png).convert("RGB"))
            # The shot sits in the middle; red first, then blue.
            r, g, b = frames[0].getpixel((540, 960))
            self.assertTrue(r > 180 and b < 80, (r, g, b))
            r, g, b = frames[1].getpixel((540, 960))
            self.assertTrue(b > 180 and r < 80, (r, g, b))
            # Captions change with the subtitles.
            self.assertNotEqual(frames[0].crop((0, 1500, 1080, 1700)).tobytes(), frames[1].crop((0, 1500, 1080, 1700)).tobytes())

            # A take recorded for the first scene (3 s, its quiet start trimmed): that shot now speaks with it and runs as long as it.
            subprocess.run([ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=2", "-ar", "24000", str(out/"anlatim.wav")], check=True)
            (out/"takes").mkdir()
            subprocess.run([ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "anoisesrc=a=0.0005:d=0.4", "-f", "lavfi",
                            "-i", "sine=f=300:d=2.6", "-filter_complex", "[0][1]concat=n=2:v=0:a=1", "-c:a", "libopus",
                            str(out/"takes"/"sahne-01-20261224-175409.webm")], check=True)
            (out/"takes"/"kayitlar.json").write_text(json.dumps([{"scene": 0, "baslik": "Giriş", "file": "sahne-01-20261224-175409.webm"}]))
            shorts = check([{"shots": ["giris", "fikir"], "title": "Kaç ada?"}], doc, 24, [0, 24], 48, [])
            prepare(doc, {"shorts": shorts, "scenes": [[0, "Giriş"], [1, "Fikir"]], "duration": 2})
            build(doc, out, shorts, log=lambda _: None)
            self.assertEqual(shorts[0]["voice"], "mixed")
            self.assertAlmostEqual(shorts[0]["duration"], 3+1, delta=.2)
            self.assertAlmostEqual(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                                         str(made[0])], capture_output=True, text=True).stdout), 4, delta=.2)
            # The red shot holds its last frame while the take goes on.
            png = out/"held.png"
            subprocess.run([ffmpeg(), "-v", "error", "-ss", "2.5", "-i", str(made[0]), "-frames:v", "1", str(png)], check=True)
            r, g, b = Image.open(png).convert("RGB").getpixel((540, 960))
            self.assertTrue(r > 180 and b < 80, (r, g, b))

    def test_finds_the_newest_take_of_each_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out/"takes").mkdir()
            rows = [{"scene": 0, "baslik": "Giriş", "file": "sahne-01-20261224-100000.webm"},
                    {"scene": 0, "baslik": "Giriş", "file": "sahne-01-20261224-110000.webm"},
                    {"scene": 5, "baslik": "Son", "file": "sahne-06-20261224-120000.wav"},
                    {"scene": 1, "baslik": "Orta", "file": "../bolum.mp4"},
                    {"scene": 1, "baslik": "Yok", "file": "sahne-02-20261224-130000.webm"}]
            for row in rows[:3]+rows[4:]:
                (out/"takes"/row["file"]).write_bytes(b"x")
            (out/"takes"/"kayitlar.json").write_text(json.dumps(rows))
            # The same scene first, else the only scene of that name; never a file outside takes/.
            self.assertEqual({k: v.name for k, v in own_takes(out, ["Giriş", "Orta", "Son"]).items()},
                             {0: "sahne-01-20261224-110000.webm", 2: "sahne-06-20261224-120000.wav"})
            self.assertEqual(own_takes(out, ["Son", "Son"]), {})
            (out/"takes"/"kayitlar.json").write_text("{bozuk")
            self.assertEqual(own_takes(out, ["Giriş"]), {})


class ShortsTimingTest(unittest.TestCase):
    @staticmethod
    def speech(parts, rate):
        """Tones standing in for words: (seconds, pitch) with 0 pitch for silence."""
        out = []
        for seconds, pitch in parts:
            t = np.arange(round(seconds*rate))/rate
            out.append(.2*np.sin(2*np.pi*pitch*t)*(1+.5*np.sin(2*np.pi*4*t)) if pitch else np.zeros(t.size))
        return np.concatenate(out)

    def test_subtitles_follow_the_take(self):
        # The episode reads three sentences quickly; the take reads them slower, with a pause inside the first.
        reference = self.speech([(.3, 0), (1, 300), (.25, 0), (1, 1200), (.25, 0), (1, 2400), (.3, 0)], 16000)
        cues = [(.3, 1.3, "Bir"), (1.55, 2.55, "İki"), (2.8, 3.8, "Üç")]
        take = self.speech([(.2, 0), (.9, 300), (.4, 0), (.9, 300), (.5, 0), (2, 1200), (.6, 0), (1.5, 2400), (.2, 0)], RATE)
        timed = retime(take, cues, reference)
        self.assertEqual([c for _, _, c in timed], ["Bir", "İki", "Üç"])
        starts = [a for a, _, _ in timed]
        self.assertAlmostEqual(starts[0], .2, delta=.15)
        # Each break sits in the middle of the pause before its sentence, not in the pause inside the first one.
        self.assertAlmostEqual(starts[1], 2.65, delta=.2)
        self.assertAlmostEqual(starts[2], 5.2, delta=.2)
        self.assertTrue(all(a < b for a, b, _ in timed))
        # Without the episode's reading the breaks go by syllables and still keep their order.
        plain = retime(take, cues)
        self.assertTrue(plain[0][0] < plain[1][0] < plain[2][0] < plain[2][1])
        self.assertEqual(retime(np.zeros(RATE), cues, reference), [])


class ShortsServerTest(unittest.TestCase):
    def test_lists_and_serves_only_made_shorts(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(studio, "OUT", Path(tmp).resolve()):
            folder = Path(tmp).resolve()/"Ders-1"
            (folder/"shorts").mkdir(parents=True)
            (folder/"bolum.mp4").write_bytes(b"film")
            (folder/"shorts"/"01-giris.mp4").write_bytes(b"short")
            (folder/"shorts"/"gizli.txt").write_text("x")
            (Path(tmp)/"disari.mp4").write_bytes(b"secret")
            (folder/"shorts"/"03-link.mp4").symlink_to(Path(tmp)/"disari.mp4")
            episode = {"title": "Ders", "scenes": [[0, "Giriş"]], "duration": 4.0,
                       "shorts": [{"title": "Kısa", "description": "#Shorts", "duration": 3.5, "file": "shorts/01-giris.mp4"},
                                  {"title": "Yok", "file": "shorts/02-yok.mp4"}, {"title": "Dışarı", "file": "../bolum.mp4"}, "x"]}
            (folder/"YouTube.html").write_text(studio.EPISODE+json.dumps(episode)+"</script>", encoding="utf-8")
            row = studio.films()[0]
            self.assertEqual(row["shorts"], [{"title": "Kısa", "description": "#Shorts", "duration": 3.5,
                                              "video": "output/Ders-1/shorts/01-giris.mp4", "filename": "Ders-1-01-giris.mp4",
                                              "voice": ""}])
            server = studio.ThreadingHTTPServer(("127.0.0.1", 0), studio.Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                def get(path):
                    con = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                    con.request("GET", path)
                    response = con.getresponse()
                    body = response.read()
                    con.close()
                    return response.status, response.getheader("Content-Type"), body
                self.assertEqual(get("/output/Ders-1/shorts/01-giris.mp4"), (200, "video/mp4", b"short"))
                for path in ["/output/Ders-1/shorts/gizli.txt", "/output/Ders-1/shorts/02-yok.mp4", "/output/Ders-1/shorts/03-link.mp4",
                             "/output/Ders-1/shorts/..%2Fbolum.mp4", "/output/Ders-1/shorts/01-GIRIS.mp4", "/output/yok/shorts/01-giris.mp4"]:
                    self.assertEqual(get(path)[0], 404, path)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
