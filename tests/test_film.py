import base64
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

try:
    import numpy
    import yaml
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson.audio import ffmpeg
from tools.lesson.film import NAME, build
import studio


def frames(path):
    info = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", "-i", str(path), "-map", "0:v:0",
                           "-f", "null", "-"], capture_output=True, text=True).stderr
    return int(re.findall(r"frame=\s*(\d+)", info)[-1])


class FilmProjectTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)

    def test_each_scene_gets_its_own_shot(self):
        subprocess.run([ffmpeg(), "-v", "error", "-nostdin", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=24",
                        "-t", "3", "-pix_fmt", "yuv420p", str(self.out/"bolum.mp4")], check=True)
        project = {"version": 2, "title": "Deneme", "captions": True, "progress": True, "fade": True,
                   "scenes": [{"tip": "model", "baslik": "Bir", "sure": 30/24, "voice": "data:audio/wav;base64,"},
                              {"tip": "model", "baslik": "İki", "sure": 42/24}]}
        (self.out/"proje.sahne").write_text(json.dumps(project), encoding="utf-8")
        data = json.loads(build(self.out).read_text(encoding="utf-8"))
        self.assertEqual((data["captions"], data["progress"], data["fade"]), (False, False, False))
        self.assertEqual([s["tip"] for s in data["scenes"]], ["film", "film"])
        self.assertEqual(data["scenes"][0]["voice"], "data:audio/wav;base64,")
        for i, (scene, count) in enumerate(zip(data["scenes"], [30, 42])):
            head, payload = scene["pic"].split(",", 1)
            self.assertEqual(head, "data:video/mp4;base64")
            clip = self.out/f"clip{i}.mp4"
            clip.write_bytes(base64.b64decode(payload))
            self.assertEqual(frames(clip), count)
        self.assertEqual(sorted(p.name for p in self.out.iterdir() if not p.name.startswith("clip")),
                         sorted(["bolum.mp4", "proje.sahne", NAME]))
        # Studio cannot serve a folder outside output/, so the project gets no video for YouTube.
        self.assertNotIn("video", data)

    def test_keeps_the_youtube_texts_and_chapter_names(self):
        subprocess.run([ffmpeg(), "-v", "error", "-nostdin", "-f", "lavfi", "-i", "testsrc=size=64x36:rate=24",
                        "-t", "2", "-pix_fmt", "yuv420p", str(self.out/"bolum.mp4")], check=True)
        project = {"version": 2, "title": "Ada sayısı", "scenes": [{"tip": "code", "baslik": "Bir", "sure": 1},
                                                                  {"tip": "code", "baslik": "İki", "sure": 1}]}
        (self.out/"proje.sahne").write_text(json.dumps(project), encoding="utf-8")
        episode = {"title": "Number of Islands | Kodlama", "description": "Açıklama", "tags": "BFS, DFS", "comment": "Yorum",
                   "footer": "#Python", "name": "Ada sayısı", "scenes": [[0, "Soru: Number of Islands"], [1, "BFS adım adım"]]}
        (self.out/"YouTube.html").write_text(studio.EPISODE+json.dumps(episode)+"</script>", encoding="utf-8")
        data = json.loads(build(self.out).read_text(encoding="utf-8"))
        self.assertEqual([s["baslik"] for s in data["scenes"]], ["Soru: Number of Islands", "BFS adım adım"])
        self.assertEqual(data["publication"], {k: episode[k] for k in ("title", "description", "tags", "comment", "footer")})
        # A page made for another cut of the film leaves the scenes alone.
        episode["scenes"] = episode["scenes"][:1]
        (self.out/"YouTube.html").write_text(studio.EPISODE+json.dumps(episode)+"</script>", encoding="utf-8")
        data = json.loads(build(self.out).read_text(encoding="utf-8"))
        self.assertEqual([s["baslik"] for s in data["scenes"]], ["Bir", "İki"])
        self.assertNotIn("publication", data)

    def test_links_the_film_only_where_studio_serves_it(self):
        subprocess.run([ffmpeg(), "-v", "error", "-nostdin", "-f", "lavfi", "-i", "testsrc=size=64x36:rate=24",
                        "-t", "0.5", "-pix_fmt", "yuv420p", str(self.out/"kaynak.mp4")], check=True)
        project = json.dumps({"version": 2, "scenes": [{"tip": "model", "sure": 0.5}]})
        episode = studio.EPISODE + json.dumps({"scenes": [[0, "Giriş"]], "duration": 0.5}) + "</script>"
        videos = {}
        with patch("tools.lesson.film.OUTPUT", self.out):
            for name in ["Dron-ı", "Dron-2", "Dron 3", ".gizli"]:
                folder = self.out/name
                folder.mkdir()
                shutil.copy(self.out/"kaynak.mp4", folder/"bolum.mp4")
                (folder/"proje.sahne").write_text(project, encoding="utf-8")
                (folder/"YouTube.html").write_text(episode, encoding="utf-8")
                if name == "Dron-ı":
                    (folder/"kapak.jpg").write_bytes(b"jpg")
                made = json.loads(build(folder).read_text(encoding="utf-8"))
                videos[name] = made.get("video")
                # Studio keeps the recordings of a served film in its own folder.
                self.assertEqual(made.get("folder"), name if made.get("video") else None)
        self.assertEqual(videos["Dron-ı"], {"src": "output/Dron-%C4%B1/bolum.mp4", "filename": "Dron-ı.mp4",
                                           "label": "Bitmiş film", "cover": "output/Dron-%C4%B1/kapak.jpg"})
        self.assertEqual(videos["Dron-2"]["cover"], "")
        # The links must be the ones the server lists and serves.
        with patch.object(studio, "OUT", self.out):
            served = {row["id"]: row["video"] for row in studio.films()}
        self.assertEqual(served, {name: video["src"] for name, video in videos.items() if video})
        self.assertEqual(sorted(served), ["Dron-2", "Dron-ı"])

    def test_requires_a_finished_render(self):
        with self.assertRaises(ValueError):
            build(self.out)


class FilmServerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name).resolve()/"output"
        self.out.mkdir()
        patcher = patch.object(studio, "OUT", self.out)
        patcher.start()
        self.addCleanup(patcher.stop)
        episode = {"title": "Dron", "label": "Yerel çıktı", "scenes": [[0, "Giriş"], [2.5, "Son"]],
                   "duration": 4.0, "description": "Açıklama"}
        self.folder = self.out/"Dron-1"
        self.folder.mkdir()
        (self.folder/"bolum.mp4").write_bytes(b"0123456789")
        (self.folder/"film.sahne").write_text("{}", encoding="utf-8")
        (self.folder/"YouTube.html").write_text(studio.EPISODE+json.dumps(episode)+"</script>", encoding="utf-8")
        (self.folder/"gizli.txt").write_text("x", encoding="utf-8")
        hidden = self.out/".voicebox"
        hidden.mkdir()
        (hidden/"bolum.mp4").write_bytes(b"x")
        (self.out/"yarim").mkdir()
        (self.out/"yarim"/"bolum.mp4").write_bytes(b"x")
        (self.out/"disari").symlink_to(Path(tmp.name), target_is_directory=True)

    def test_lists_only_finished_lessons(self):
        rows = studio.films()
        self.assertEqual([r["id"] for r in rows], ["Dron-1"])
        row = rows[0]
        self.assertEqual(row["video"], "output/Dron-1/bolum.mp4")
        self.assertEqual(row["project"], "output/Dron-1/film.sahne")
        self.assertEqual(row["cover"], "")
        self.assertEqual(row["scenes"], [[0.0, "Giriş"], [2.5, "Son"]])
        self.assertEqual(row["description"], "Açıklama")
        for name in ["..", ".voicebox", "disari", "a/b", ""]:
            self.assertIsNone(studio.film_folder(name))

    def test_serves_ranges_inside_output_only(self):
        server = studio.ThreadingHTTPServer(("127.0.0.1", 0), studio.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def get(path, **headers):
            con = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
            con.request("GET", path, headers=headers)
            response = con.getresponse()
            body = response.read()
            con.close()
            return response.status, response.getheader("Content-Range"), body

        self.assertEqual(get("/output/Dron-1/bolum.mp4"), (200, None, b"0123456789"))
        self.assertEqual(get("/output/Dron-1/bolum.mp4", Range="bytes=2-5"), (206, "bytes 2-5/10", b"2345"))
        self.assertEqual(get("/output/Dron-1/bolum.mp4", Range="bytes=-3"), (206, "bytes 7-9/10", b"789"))
        self.assertEqual(get("/output/Dron-1/bolum.mp4", Range="bytes=20-")[0], 416)
        for path in ["/output/Dron-1/gizli.txt", "/output/.voicebox/bolum.mp4", "/output/disari/output/Dron-1/bolum.mp4",
                     "/output/..%2Foutput%2FDron-1/bolum.mp4", "/output/disari/bolum.mp4"]:
            self.assertEqual(get(path)[0], 404, path)
        status, _, body = get("/filmler")
        self.assertEqual((status, [r["id"] for r in json.loads(body)]), (200, ["Dron-1"]))

    def test_keeps_every_take_in_the_project_folder(self):
        (self.folder/"film.sahne").write_text(json.dumps({"version": 2, "title": "Dron \"1\" nasıl?", "scenes": []}), encoding="utf-8")
        self.assertEqual(studio.films()[0]["heading"], "Dron \"1\" nasıl?")
        server = studio.ThreadingHTTPServer(("127.0.0.1", 0), studio.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        host = f"127.0.0.1:{server.server_port}"

        def call(method, path, body=None, **headers):
            con = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
            con.request(method, path, body=body, headers=headers)
            response = con.getresponse()
            data = response.read()
            con.close()
            return response.status, response.getheader("Content-Type"), data

        def keep(folder, scene, data, kind="audio/webm;codecs=opus", title="Giri%C5%9F"):
            status, _, body = call("POST", f"/kayit/{folder}/{scene}", data, Origin="http://"+host, Host=host,
                                   **{"X-Sahne": "1", "Content-Type": kind, "X-Baslik": title})
            self.assertEqual(status, 200)
            return json.loads(body)

        first, second = keep("Dron-1", 0, b"\x1aE\xdf\xa3bir"), keep("Dron-1", 0, b"\x1aE\xdf\xa3iki")
        keep("Dron-1", 1, b"RIFFuc", "audio/wav", "Son")
        # Every take is kept; none overwrites another.
        self.assertNotEqual(first["file"], second["file"])
        self.assertRegex(first["path"], r"^output/Dron-1/takes/sahne-01-\d{8}-\d{6}\.webm$")
        rows = json.loads(call("GET", "/kayitlar/Dron-1")[2])
        self.assertEqual([(r["scene"], r["baslik"]) for r in rows], [(0, "Giriş"), (0, "Giriş"), (1, "Son")])
        self.assertEqual(call("GET", "/output/Dron-1/takes/"+second["file"])[1:], ("audio/webm", b"\x1aE\xdf\xa3iki"))
        self.assertTrue(rows[2]["file"].endswith(".wav"))
        # A project without a film gets its own folder. Other names and types are refused.
        self.assertTrue(keep("proje-yeni-ab12", 2, b"OggS", "audio/ogg")["file"].endswith(".ogg"))
        self.assertTrue((self.out/"proje-yeni-ab12"/"takes").is_dir())
        for folder, kind in [("yok", "audio/webm"), ("..", "audio/webm"), ("Dron-1", "text/html"), ("Proje-X", "audio/webm")]:
            self.assertIn("error", keep(folder, 0, b"x", kind))
        self.assertIn("error", keep("Dron-1", 80, b"x"))
        self.assertFalse((self.out/"yok").exists())
        self.assertEqual(call("POST", "/kayit/Dron-1/0", b"x", Host=host, **{"X-Sahne": "1"})[0], 403)
        for path in ["/output/Dron-1/takes/kayitlar.json", "/output/Dron-1/takes/../bolum.mp4", "/output/Dron-1/takes/x.webm"]:
            self.assertEqual(call("GET", path)[0], 404, path)
        self.assertEqual(json.loads(call("GET", "/kayitlar/yok")[2]), [])


if __name__ == "__main__":
    unittest.main()
