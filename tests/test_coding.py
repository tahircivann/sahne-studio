import copy
import random
import subprocess
import tempfile
import unittest
from collections import deque
from pathlib import Path

try:
    import numpy as np  # noqa: F401
    from PIL import Image
    import yaml
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson import coding, read
from tools.lesson.audio import plan

ROOT = Path(__file__).resolve().parents[1]
EPISODE = ROOT/"examples"/"kodlama"/"ada-sayisi"/"bolum.yaml"
GRIDS = [["11000", "11000", "00100", "00011"], [], ["1"], ["0"], ["111", "010", "111"], ["101", "010", "101"]]


def shown(name):
    """The code of the episode as the video shows it."""
    return "\n".join(coding.load(EPISODE)["code"][name]["lines"])


def islands(events):
    return events[-1][2]


class CodingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        random.seed(7)
        self.grids = GRIDS + [["".join(random.choice("01") for _ in range(c)) for _ in range(r)]
                              for r, c in [(5, 7), (8, 8), (12, 16), (3, 1), (1, 9)]]

    def screens(self, doc):
        """Point the episode's recordings at small test files: red video for most, a blue picture for kod."""
        from tools.lesson.audio import ffmpeg
        clip, still = self.tmp/"kirmizi.mp4", self.tmp/"mavi.png"
        if not clip.exists():
            subprocess.run([ffmpeg(), "-v", "error", "-nostdin", "-f", "lavfi", "-i", "color=c=red:size=320x200:rate=30",
                            "-t", "1", "-pix_fmt", "yuv420p", str(clip)], check=True)
            Image.new("RGB", (300, 300), (0, 0, 255)).save(still)
        for name, spec in doc["screens"].items():
            spec["file"] = still if name == "kod" else clip
        return doc

    def write(self, doc, name="bolum.yaml"):
        path = self.tmp/name
        path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return path

    def test_animation_counts_what_the_shown_code_returns(self):
        scope = {}
        exec(shown("bfs"), scope)
        for grid in self.grids:
            expected = scope["num_islands"](grid)
            self.assertEqual(islands(coding.traverse(grid, "bfs")), expected, grid)
            self.assertEqual(islands(coding.traverse(grid, "dfs")), expected, grid)
            if grid:
                # The in-place variant counts the same and leaves no land behind.
                board = [list(row) for row in grid]
                state = dict(grid=board, rows=len(board), cols=len(board[0]), islands=0, DIRS=coding.DIRS, deque=deque)
                exec(shown("yerinde"), state)
                self.assertEqual(state["islands"], expected, grid)
                self.assertNotIn("1", {v for row in board for v in row})
        self.assertEqual([islands(coding.traverse(g, "bfs")) for g in GRIDS[:4]], [3, 0, 1, 0])

    def test_events_follow_the_queue_and_mark_on_push(self):
        events = coding.traverse(GRIDS[0], "bfs")
        first = [(k, cell) for k, cell, _ in events[:events.index(("done", (0, 0), 1))+1]]
        self.assertEqual(first, [("scan", (0, 0)), ("found", (0, 0)), ("pop", (0, 0)), ("push", (1, 0)), ("push", (0, 1)),
                                 ("pop", (1, 0)), ("push", (1, 1)), ("pop", (0, 1)), ("pop", (1, 1)), ("done", (0, 0))])
        for grid in self.grids:
            for algo in ("bfs", "dfs"):
                events = coding.traverse(grid, algo)
                entered = [cell for kind, cell, _ in events if kind in ("found", "push")]
                land = {(r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v == "1"}
                self.assertEqual(len(entered), len(set(entered)))
                self.assertEqual(set(entered), land)
                self.assertEqual(sorted(cell for kind, cell, _ in events if kind == "pop"), sorted(entered))
                states = coding.replay(events)
                self.assertEqual(states[-1]["frontier"], [])
                self.assertEqual(set(states[-1]["island"]), land)
        # Iterative DFS takes the newest cell first.
        stack = [(k, c) for k, c, _ in coding.traverse(["111"], "dfs")[:8]]
        self.assertEqual(stack[:5], [("scan", (0, 0)), ("found", (0, 0)), ("pop", (0, 0)), ("push", (0, 1)), ("pop", (0, 1))])

    def test_labels_and_line_ranges(self):
        self.assertEqual(coding.label(("push", (1, 0), 1), "bfs"), "(1,0) işaretlendi, kuyruğa girdi")
        self.assertEqual(coding.label(("pop", (2, 2), 2), "dfs"), "(2,2) yığından çıktı")
        self.assertEqual(coding.label(("scan", (0, 2), "su"), "bfs"), "(0,2) su, geç")
        self.assertEqual(coding.label(("end", None, 3), "bfs"), "Tarama bitti • 3 ada")
        self.assertEqual(coding.spans("7-9, 12", 20, "x"), [(7, 9), (12, 12)])
        self.assertEqual(coding.spans(4, 20, "x"), [(4, 4)])
        self.assertEqual(coding.spans("", 20, "x"), [])
        for bad in ["9-7", "0", "21", "a-b", [1, 2]]:
            with self.assertRaises(ValueError):
                coding.spans(bad, 20, "x")

    def test_episode_loads_with_windows_and_beats(self):
        doc = coding.load(EPISODE)
        shots = {s["id"]: s for s in doc["shots"]}
        self.assertEqual(shots["ilk-ada"]["layout"], "split")
        self.assertEqual(shots["giris"]["layout"], "stage")
        for name, size in [("ilk-ada", 10), ("diger-adalar", 28)]:
            start, stop = shots[name]["window"]
            self.assertEqual(stop-start, size)
            self.assertEqual(sum(shots[name]["beats"]), size)
        self.assertEqual(shots["diger-adalar"]["window"][1], len(shots["diger-adalar"]["events"]))
        self.assertEqual(shots["kod"]["focus"][1], [(6, 7)])
        self.assertEqual(shots["yerinde"]["focus"][1], [(6, 6), (14, 14)])
        rows = coding.describe(doc)
        self.assertTrue(rows[0].startswith("Olaylar • ilk-ada • 10 olay"))
        self.assertEqual(len(rows), 2+10+28)
        # The game shot shows one recording per sentence, files resolved beside bolum.yaml.
        self.assertEqual(shots["oyun"]["screen"], ["kesif", "kesif", "pilot", "dfs", "kod", "zorluk", "ciz"])
        self.assertEqual(doc["screens"]["kod"]["file"], EPISODE.parent/"ekran"/"kod.mp4")
        self.assertEqual(doc["screens"]["kod"]["url"], "tahircivann.github.io/ada-avi")
        marks = doc["code"]["bfs"]["marks"]
        lines = doc["code"]["bfs"]["lines"]
        self.assertIn("popleft", lines[marks["pop"][0][0]-1])
        self.assertIn("seen.add((nx, ny))", lines[marks["push"][0][0]-1])

    def test_rejects_bad_episodes(self):
        base = read(EPISODE)
        shots = {s["id"]: i for i, s in enumerate(base["shots"])}

        def broken(change, reason):
            doc = copy.deepcopy(base)
            change(doc)
            with self.assertRaisesRegex(ValueError, reason):
                coding.load(self.write(doc))
        broken(lambda d: d["shots"][shots["ilk-ada"]].update(beats=[1, 1, 3, 2, 0, 2]), "beats")
        broken(lambda d: d["shots"][shots["kod"]].update(focus=["", "6-7"]), "focus")
        broken(lambda d: d["shots"][shots["kod"]].update(focus=["", 6, 9, 12, 17, 24, 99]), "satırı")
        broken(lambda d: d["grids"].update(ornek=["110", "11"]), "grid ornek")
        broken(lambda d: d["grids"].update(ornek=["120"]), "grid ornek")
        broken(lambda d: d["code"]["bfs"].update(marks={"visit": 3}), "marks")
        broken(lambda d: d["code"]["bfs"].update(text="x = 1\n" + "y" * 81), "80 karakter")
        broken(lambda d: d["shots"][shots["giris"]]["view"].update(grid="yok"), "grid bulunamadı")
        broken(lambda d: d["shots"][shots["giris"]]["view"].update(play={"algo": "a*"}), "bfs veya dfs")
        broken(lambda d: d["shots"][shots["giris"]]["view"].update(cards=[{"label": "x", "value": "1"}]), "birini seç")
        broken(lambda d: d["shots"][shots["fikir"]].update(lines=[]), "madde")
        broken(lambda d: d.update(kind="ders"), "kind: kod")
        broken(lambda d: d["shots"][shots["oyun"]]["view"].update(screen=["kesif", "pilot"]), "screen için")
        broken(lambda d: d["shots"][shots["oyun"]]["view"].update(screen="yok"), "screen için")
        broken(lambda d: d["shots"][shots["oyun"]]["view"].update(grid="ornek"), "birini seç")
        broken(lambda d: d["screens"].update(kesif={"file": "ekran/kesif.gif"}), "ekran kesif")
        broken(lambda d: d["screens"].update(kesif={"file": "ekran/kesif.mp4", "url": "x"*61}), "60 karakter")

    def test_screen_recordings_play_per_sentence(self):
        doc = self.screens(coding.load(EPISODE))
        doc["audio"]["mode"] = "silent"
        doc["render"]["height"] = 720
        out = self.tmp/"cikti"
        out.mkdir()
        plan(doc, EPISODE.parent, out)
        i = next(i for i, s in enumerate(doc["shots"]) if s["id"] == "oyun")
        shot, design, fps = doc["shots"][i], coding.Design(doc), doc["render"]["fps"]
        middle = design.pt(762+1076/2, 125+(44+766)/2)

        def color(sec):
            return design.frame(i, int(sec*fps)).getpixel(middle)
        cues = shot["cues"]
        red, blue = color(.5), color((cues[4]["start"]+cues[4]["end"])/2)
        self.assertTrue(red[0] > 200 and red[2] < 60, red)
        self.assertTrue(blue[2] > 200 and blue[0] < 60, blue)
        # A recording shorter than its sentences holds its last frame.
        self.assertTrue(color(cues[1]["end"]-.1)[0] > 200)
        self.assertNotIn("Ekran", "".join(coding.describe(doc)))
        doc["screens"]["ciz"]["file"] = self.tmp/"yok.mp4"
        with self.assertRaisesRegex(ValueError, "Ekran kaydı bulunamadı"):
            coding.Design(doc).frame(i, int(cues[-1]["start"]*fps)+1)

    def test_detects_coding_episodes(self):
        self.assertTrue(coding.is_coding(EPISODE))
        self.assertFalse(coding.is_coding(ROOT/"examples"/"esp32"/"bolum.yaml"))
        self.assertFalse(coding.is_coding(self.tmp/"yok.yaml"))
        (self.tmp/"bozuk.yaml").write_text("kind: [kod\n", encoding="utf-8")
        self.assertFalse(coding.is_coding(self.tmp/"bozuk.yaml"))

    def test_highlighting_tokens(self):
        kinds = {(piece, kind) for _, _, piece, kind in coding.tokens(['for r in range(rows):  # her satır', '    x = "1" + 0'])}
        for pair in [("for", "keyword"), ("range", "builtin"), ("# her satır", "comment"), ('"1"', "string"), ("0", "number")]:
            self.assertIn(pair, kinds)
        # An f-string keeps its text on every Python version, not only the names inside the braces.
        text = "".join(p for _, _, p, k in coding.tokens(['q = f"WHERE name = \'{ad}\'"']) if k == "string")
        self.assertIn("WHERE name = '", text)
        # A prompt in a .md panel is not coloured as Python.
        self.assertEqual({k for *_, k in coding.tokens(["# Başlık", "Bu for bir istem."], False)}, {"comment", "name"})
        # Unbalanced code still draws, as plain text.
        self.assertEqual(coding.tokens(["print((1"])[0][3], "name")

    def test_preview_files_and_frames(self):
        doc = self.screens(coding.load(EPISODE))
        doc["audio"]["mode"] = "silent"
        doc["render"]["height"] = 720
        out = self.tmp/"cikti"
        out.mkdir()
        plan(doc, EPISODE.parent, out)
        coding.handoff(doc, out)
        design = coding.Design(doc)
        coding.proofs(design, out)
        for name in ["plan.jpg", "kapak.jpg", "studio.yaml", "proje.sahne", "cekim-plani.md", "bolumler.txt", "altyazi.srt"]:
            self.assertTrue((out/name).is_file(), name)
        studio = yaml.safe_load((out/"studio.yaml").read_text(encoding="utf-8"))
        scenes = studio["scenes"] if isinstance(studio, dict) else studio
        self.assertEqual(len(scenes), len(doc["shots"]))
        self.assertTrue(all(s["tip"] == "code" for s in scenes))
        code = {s["baslik"]: s["code"] for s in scenes}
        self.assertTrue(code["Python çözümü"].startswith("from collections import deque"))
        self.assertTrue(code["İlk ada"].startswith("for r in range(rows):\n    for c in range(cols):"))
        source = {line.strip() for spec in doc["code"].values() for line in spec["lines"]}
        for text in code.values():
            self.assertLessEqual(len(text), 850)
            self.assertTrue(all(line.strip() in source for line in text.split("\n")))
        for i, shot in enumerate(doc["shots"]):
            for f in (0, shot["frames"]//2, shot["frames"]-1):
                self.assertEqual(design.frame(i, f).size, (1280, 720))
        # The traversal ends on the answer before the shot ends.
        last = next(i for i, s in enumerate(doc["shots"]) if s["id"] == "diger-adalar")
        state, event, _, _ = design.moment(doc["shots"][last], doc["shots"][last]["frames"]/doc["render"]["fps"])
        self.assertEqual((event[0], state["count"]), ("end", 3))


if __name__ == "__main__":
    unittest.main()
