import copy
import math
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import numpy as np
    import yaml
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson import load, read
from tools.lesson.geometry import Catalog, assemble, evaluate
from tools.lesson.katalog import compare, locked
from tools.lesson.review import write_draft
from tools.lesson.shots import (AREA, CAMERAS, HEIGHT, LEFT, SAMPLES, TOP, WIDTH, Scene, box, camera,
                                explode, move, offsets, overlap, place, pose)
from tools.lesson.start import EXAMPLES, start

ROBOT = EXAMPLES / "robot"
BOX = {"shape": "box", "size": [1, 1, 1], "color": "#ffffff"}


def middle(part):
    mesh = part.mesh.reshape(-1, 3)
    return (mesh.min(0) + mesh.max(0)) / 2


def width(part):
    mesh = part.mesh.reshape(-1, 3)
    return mesh.max(0) - mesh.min(0)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.sheet("test", {
            "kutu@1": {"params": {"en": {"default": 2, "min": 1, "max": 10}, "renk": {"default": "k"}},
                       "points": {"ust": [0, "en/2", 0]},
                       "shapes": [{"shape": "box", "size": ["en", "en", "en"], "color": "$renk"}]},
            "kutu@2": {"shapes": [{"shape": "box", "size": [1, 1, 1], "color": "k"}]},
            "a@1": {"shapes": [{"use": "b@1"}]},
            "b@1": {"shapes": [{"use": "a@1"}]},
        })
        self.sheet("santim", {"kup@1": {"shapes": [{"shape": "box", "size": [1, 1, 1], "color": "k"}]}}, "cm")

    def sheet(self, name, parts, unit="mm"):
        data = dict(version=1, unit=unit, palette={"k": "#112233"}, parts=parts)
        (self.folder / f"{name}.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")

    def build(self, *items, **model):
        return assemble(dict(model, assembly=list(items)), Catalog(self.folder))

    def fails(self, pattern, *items, **model):
        with self.assertRaisesRegex(ValueError, pattern):
            self.build(*items, **model)

    def test_versions_and_names(self):
        self.fails("Sürüm yaz: test/kutu@2", {"use": "test/kutu"})
        self.fails("Mevcut sürümler: 1, 2", {"use": "test/kutu@3"})
        self.fails("Katalog dosyası yok", {"use": "yok/kutu@1"})
        self.fails("Kütüphanede yok", {"use": "kutu"})
        self.fails("Döngüsel parça tanımı: test/a@1 → test/b@1 → test/a@1", {"use": "test/a@1"})
        parts, _, _ = self.build({"use": "test/kutu@2"})
        self.assertEqual(parts[0].rgb, "#112233")

    def test_parameters_and_points(self):
        self.fails("en = 20, izin verilen aralık 1–10", {"use": "test/kutu@1", "with": {"en": 20}})
        self.fails("bilinmeyen parametre: boy", {"use": "test/kutu@1", "with": {"boy": 1}})
        self.fails("parametre almaz", {"use": "test/kutu@2", "with": {"en": 1}})
        self.fails("tanınmayan alanlar", dict(BOX, colour="#ffffff"))
        parts, _, anchors = self.build({"use": "test/kutu@1", "with": {"en": 4, "renk": "#abcdef"},
                                        "at": [1, 0, 0], "anchor": "x"})
        np.testing.assert_allclose(width(parts[0]), [4, 4, 4])
        self.assertEqual(parts[0].rgb, "#abcdef")
        np.testing.assert_allclose(anchors["x"][1], [1, 0, 0])
        np.testing.assert_allclose(anchors["x.ust"][1], [1, 2, 0])
        # The episode palette may recolour a catalog colour by name.
        parts, _, _ = self.build({"use": "test/kutu@2"}, palette={"k": "#445566"})
        self.assertEqual(parts[0].rgb, "#445566")

    def test_units(self):
        self.fails("Farklı birimli", {"use": "test/kutu@2"}, {"use": "santim/kup@1"})
        parts, _, _ = self.build({"use": "test/kutu@2"}, {"use": "santim/kup@1"}, unit="mm")
        np.testing.assert_allclose([width(p)[0] for p in parts], [1, 10])
        parts, _, _ = self.build({"use": "santim/kup@1"}, unit="m")
        np.testing.assert_allclose(width(parts[0]), [.01] * 3)

    def test_expressions(self):
        self.assertEqual(evaluate("max(1, en*2) - 1", {"en": 3}), 5)
        self.assertAlmostEqual(evaluate("sqrt(16) + sin(90) - cos(90) + abs(-1)", {}), 6)
        for bad in ["__import__('os')", "en.real", "x", "2**8", "(1", "[1]", "lambda: 1", "en if en else 1",
                    "max(en, key=abs)", "1/0", "1e308*10"]:
            with self.subTest(bad), self.assertRaises(ValueError):
                evaluate(bad, {"en": 3})
        with self.assertRaisesRegex(ValueError, "tırnak"):
            evaluate("max(0.18", {})

    def test_arrays_and_anchor_suffixes(self):
        parts, _, anchors = self.build(dict(BOX, count=3, step=[10, 0, 0], anchor="k"))
        np.testing.assert_allclose([middle(p) for p in parts], [[-10, 0, 0], [0, 0, 0], [10, 0, 0]], atol=1e-9)
        self.assertEqual(sorted(anchors), ["k1", "k2", "k3"])
        parts, _, _ = self.build(dict(BOX, count=[2, 1, 2], step=[4, 0, 6]))
        self.assertEqual(sorted(tuple(middle(p).round(6)) for p in parts),
                         [(-2, 0, -3), (-2, 0, 3), (2, 0, -3), (2, 0, 3)])
        parts, _, _ = self.build(dict(BOX, at=[5, 0, 0], around=4))
        angles = sorted(round(math.degrees(math.atan2(m[2], m[0]))) % 360 for m in map(middle, parts))
        self.assertEqual(angles, [0, 90, 180, 270])
        np.testing.assert_allclose([np.hypot(m[0], m[2]) for m in map(middle, parts)], [5] * 4)
        self.fails("birlikte kullanılamaz", dict(BOX, count=2, step=[1, 0, 0], around=2))
        self.fails("count için step gir", dict(BOX, count=2))
        self.fails("En fazla 256 kopya", dict(BOX, count=[20, 1, 20], step=[1, 0, 1]))

    def test_on_and_wire(self):
        parts, _, _ = self.build(dict(BOX, at=[3, 4, 5], anchor="tepe"), dict(BOX, on="tepe", at=[0, 1, 0]))
        np.testing.assert_allclose(middle(parts[1]), [3, 5, 5])
        self.fails("önce tanımlanmalı", dict(BOX, on="yok"))
        wire = {"shape": "wire", "points": [[0, 0, 0], [10, 0, 0], [10, 10, 0]], "diameter": 1, "color": "#ffffff"}
        parts, _, _ = self.build(wire)
        mesh = parts[0].mesh.reshape(-1, 3)
        np.testing.assert_allclose([mesh.min(0)[0], mesh.max(0)[1]], [0, 10], atol=1e-9)
        self.assertLessEqual(mesh.max(0)[0], 10.5 + 1e-9)
        self.fails("2–64 nokta", dict(wire, points=[[0, 0, 0]]))

    def test_published_versions_unchanged(self):
        _, new, changed, removed = compare(Catalog(), locked())
        self.assertEqual((changed, removed), ([], []),
                         "Yayımlanmış sürümü değiştirme. Yeni sürüm ekle: python -m tools.lesson.katalog")
        self.assertEqual(new, [], "Yeni sürümleri kilide ekle: python -m tools.lesson.katalog --kilit")


class ShotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parts, groups, anchors = assemble(read(ROBOT / "parcalar.yaml"))
        cls.scene, cls.groups = Scene(parts, anchors), sorted(groups)

    def shot(self, **extra):
        return dict(show=list(self.groups), **extra)

    def inside(self, shot, groups):
        """Every point of the groups, at every sampled time, is inside the model area."""
        for t in SAMPLES:
            cam, focus, zoom = pose(shot, t)
            shifts = offsets(shot, t)
            uv = (self.scene.cloud(groups, shifts) - focus) @ cam[:2].T * zoom
            x, y = LEFT + WIDTH/2 + uv[:, 0], TOP + HEIGHT/2 - uv[:, 1]
            self.assertTrue(x.min() >= LEFT - 1 and x.max() <= LEFT + WIDTH + 1, (shot["camera"], t))
            self.assertTrue(y.min() >= TOP - 1 and y.max() <= TOP + HEIGHT + 1, (shot["camera"], t))

    def test_named_cameras_keep_the_target_in_frame(self):
        for preset in CAMERAS:
            for target in [None, "motor", ["sol-teker", "sag-teker"]]:
                groups = self.groups if target is None else [target] if isinstance(target, str) else target
                moves = {g: move(self.scene, g, "yerine-otur", "test") for g in groups[:2]}
                shot = self.shot(moves=moves)
                spec = {"preset": preset} if target is None else {"preset": preset, "target": target}
                shot["camera"] = camera(self.scene, shot, spec, "test")
                with self.subTest(preset=preset, target=target):
                    self.inside(shot, groups)
        # A point target: the anchor stays in the frame.
        shot = self.shot()
        shot["camera"] = camera(self.scene, shot, {"preset": "yakin", "target": "sag-motor.mil"}, "test")
        cam, focus, zoom = pose(shot, 1)
        u, v, _ = cam @ (self.scene.anchors["sag-motor.mil"][1] - focus) * zoom
        self.assertLess(abs(u), WIDTH/2)
        self.assertLess(abs(v), HEIGHT/2)
        for bad in ["uzak", {"preset": "genel", "target": "yok"}, {"preset": "genel", "fill": 2},
                    {"preset": "genel", "from": [0]}, {"preset": "genel", "zoom": 1}]:
            with self.subTest(bad), self.assertRaises(ValueError):
                camera(self.scene, self.shot(), bad, "test")

    def test_moves(self):
        arrive = move(self.scene, "sag-teker", {"preset": "yerine-otur", "axis": "dis"}, "test")
        self.assertEqual(arrive["interval"], [.15, .7])
        self.assertGreater(arrive["from"][0], 0)
        self.assertEqual(arrive["from"][1:], [0, 0])
        self.assertLess(move(self.scene, "sol-teker", {"preset": "yerine-otur", "axis": "dis"}, "test")["from"][0], 0)
        leave = move(self.scene, "pil", {"preset": "cikar", "distance": 30}, "test")
        self.assertEqual(leave, {"to": [0, 30, 0], "interval": [.45, .9]})
        self.assertGreaterEqual(move(self.scene, "sasi", "yerine-otur", "test")["from"][1], .12 * self.scene.size - .01)
        written = {"from": [0, 1, 0], "interval": [0, 1]}
        self.assertIs(move(self.scene, "sasi", written, "test"), written)
        for bad in ["uc", {"preset": "cikar", "axis": "w"}, {"preset": "cikar", "speed": 1},
                    {"preset": "cikar", "axis": "dis"}]:
            with self.subTest(bad), self.assertRaises(ValueError):
                move(self.scene, "sasi", bad, "test")

    def test_exploded_views(self):
        shifts = explode(self.scene, self.shot(), {"mode": "dikey", "base": "sasi"}, "test")
        self.assertNotIn("sasi", shifts)
        for above in ["kart", "surucu", "pil"]:
            self.assertGreater(shifts[above][1], 0, above)
        for below in ["motor", "sarhos"]:
            self.assertLess(shifts[below][1], 0, below)
        # The two wheels sit at the same height, so they move as one layer.
        self.assertEqual(shifts["sol-teker"], shifts["sag-teker"])
        radial = explode(self.scene, self.shot(), {"mode": "radyal", "base": "sasi"}, "test")
        self.assertLess(radial["sol-teker"][0], 0)
        self.assertGreater(radial["sag-teker"][0], 0)
        for bad in ["yatay", {"mode": "dikey", "groups": ["sasi"]}, {"mode": "dikey", "base": "yok"}]:
            with self.subTest(bad), self.assertRaises(ValueError):
                explode(self.scene, self.shot(), bad, "test")

    def test_labels_are_placed_apart(self):
        shot = self.shot(labels=[{"target": "sag-motor.mil", "text": "Mil"}, {"target": "usb.agiz", "text": "USB"},
                                 {"target": "sogutucu", "text": "Soğutucu"}, {"target": "pil.ust", "text": "Pil",
                                                                            "at": [900, 200]}])
        shot["camera"] = camera(self.scene, shot, "genel", "test")
        place(self.scene, shot)
        self.assertEqual(shot["labels"][3]["at"], [900, 200])
        boxes = [box(label["at"], label["text"]) for label in shot["labels"]]
        for label in shot["labels"][:3]:
            x, y = label["at"]
            self.assertTrue(AREA[0] <= x <= AREA[2] and AREA[1] <= y <= AREA[3], label)
        for i, a in enumerate(boxes):
            for b in boxes[i+1:]:
                self.assertEqual(overlap(a, b), 0)


class StepFormTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "episodes"

    @patch("http.client.HTTPConnection", side_effect=AssertionError)
    def test_steps_become_shots(self, connection):
        brief = read(ROBOT / "yeni.yaml")
        out = start(ROBOT / "yeni.yaml", self.root)
        text = (out / "bolum.yaml").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"(^|\s)[&*]id\d+", text), "YAML takma adı yazılmamalı")
        raw = read(out / "bolum.yaml")
        shots = {s["id"]: s for s in raw["shots"]}
        self.assertEqual(list(shots), ["giris", *(f"adim-{i:02d}" for i in range(1, 9)), "dur", "kontrol"])
        self.assertEqual(shots["giris"]["title"], brief["headline"])
        self.assertEqual(shots["adim-01"]["camera"], "genel")
        # Motors and the caster sit under the chassis, so their steps are seen from below.
        self.assertEqual(shots["adim-02"]["camera"], {"preset": "alttan-yakin", "target": "motor"})
        self.assertEqual(shots["adim-04"]["camera"]["preset"], "alttan-yakin")
        self.assertEqual(shots["adim-05"]["camera"], {"preset": "yakin", "target": "surucu"})
        self.assertEqual(shots["adim-03"]["camera"]["target"], ["sol-teker", "sag-teker"])
        self.assertEqual(set(shots["adim-03"]["moves"]), {"sol-teker", "sag-teker"})
        self.assertNotIn("moves", shots["adim-08"])
        self.assertEqual(shots["adim-08"]["stage"], shots["giris"]["stage"])
        doc, parts, _ = load(out / "bolum.yaml")
        self.assertEqual(doc["warnings"], [])
        self.assertTrue(all(len(cam) == 6 for s in doc["shots"] for cam in s["camera"]))
        self.assertTrue(all("at" in label for s in doc["shots"] for label in s.get("labels", [])))
        self.assertIn("elektronik/dc-motor@1", doc["catalog"])
        self.assertIn("8. adım", (out / "kontrol.txt").read_text(encoding="utf-8"))
        connection.assert_not_called()

    def test_bad_steps_write_nothing(self):
        brief = read(ROBOT / "yeni.yaml")
        form = ROBOT / "yeni.yaml"
        for change in [{"group": "yok"}, {"group": []}, {"camera": "uzak"}, {"move": "uc"}, {"say": []},
                       {"title": "bir\niki\nüç"}, {"zoom": 1}]:
            data = copy.deepcopy(brief)
            data["steps"][1].update(change)
            data["model"] = "parcalar.yaml"
            folder = Path(tempfile.mkdtemp(dir=self.root.parent))
            (folder / "parcalar.yaml").write_bytes((ROBOT / "parcalar.yaml").read_bytes())
            (folder / "yeni.yaml").write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
            with self.subTest(change), self.assertRaises(ValueError):
                start(folder / "yeni.yaml", self.root)
            self.assertFalse((self.root / brief["id"]).exists())
        self.assertTrue(form.is_file())

    def test_review_draft_keeps_presets(self):
        out = start(ROBOT / "yeni.yaml", self.root)
        recipe = read(out / "bolum.yaml")
        draft = Path(tempfile.mkdtemp(dir=self.root.parent))
        caption = recipe["shots"][0]["captions"][0][0]
        write_draft(read(out / "bolum.yaml"), draft, "giris", {"c1": caption}, {})
        written = read(draft / "bolum.yaml")
        self.assertEqual([s["camera"] for s in written["shots"]], [s["camera"] for s in recipe["shots"]])
        self.assertFalse({"catalog", "warnings"} & set(written))
        self.assertNotIn("show", written["shots"][0])

    def test_render_settings(self):
        out = start(ROBOT / "yeni.yaml", self.root)
        base = read(out / "bolum.yaml")
        good = dict(base, render=dict(base["render"], footer="3D ANIMATION", background=["#000000", "#102030"],
                                      grid=False, reveal=0))
        (out / "bolum.yaml").write_text(yaml.safe_dump(good, allow_unicode=True), encoding="utf-8")
        self.assertEqual(load(out / "bolum.yaml")[0]["render"]["grid"], False)
        for bad in [{"footer": "x" * 61}, {"background": ["#000000"]}, {"background": ["black", "#000000"]},
                    {"grid": "yes"}, {"reveal": 9}, {"glow": 1}]:
            data = dict(base, render=dict(base["render"], **bad))
            (out / "bolum.yaml").write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
            with self.subTest(bad), self.assertRaises(ValueError):
                load(out / "bolum.yaml")


if __name__ == "__main__":
    unittest.main()
