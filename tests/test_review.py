import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

try:
    import yaml
    import numpy
except ImportError as exc:
    raise unittest.SkipTest("tools/lesson/requirements.txt gerekli") from exc

from tools.lesson import load, read
from tools.lesson.review import ai, caution, prepare, review

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "examples" / "esp32"
TABLE = ROOT / "examples" / "ders-sablonu"
ANSWER = {"c1": "Dört motor çalışsa dron neden devrilebilir?",
          "c2": "Ters tipteki pervane yeterli itki sağlamayabilir."}


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache = self.root / "cache"
        self.path = self.root / "bolum.yaml"
        self.config = self.root / "anlatim.yaml"
        self.config.write_bytes((PILOT / self.config.name).read_bytes())
        (self.root / "parcalar.yaml").write_bytes((PILOT / "parcalar.yaml").read_bytes())
        self.doc = read(PILOT / self.path.name)
        self.doc["audio"].update(mode="voicebox", voicebox={"profile":"PRIVATE"})
        self.save()
        mock = patch.object(ai.http.client, "HTTPConnection")
        self.addCleanup(mock.stop)
        self.conn = mock.start()
        self.resp = self.conn.return_value.getresponse.return_value
        self.resp.status = 200
        self.respond(ANSWER, prompt_eval_count=154, eval_count=39)

    def save(self):
        self.path.write_text(yaml.safe_dump(self.doc, allow_unicode=True), encoding="utf-8")

    def respond(self, obj, **kwargs):
        self.resp.read.return_value = json.dumps(dict(response=json.dumps(obj), **kwargs)).encode()

    def produce(self, name=None, refresh=False):
        with redirect_stdout(io.StringIO()):
            return review(self.path, self.config, self.root / name if name else None,
                          refresh=refresh, cache=self.cache)

    def test_scoped_preview_and_copy(self):
        original = self.path.read_bytes()
        self.produce()
        self.conn.assert_not_called()
        self.assertFalse(self.cache.exists())
        usage = self.produce("take")
        self.conn.assert_called_once_with("127.0.0.1",11434,timeout=300)
        args = json.loads(self.conn.return_value.request.call_args.args[2])
        self.assertEqual(args["options"]["num_predict"],192)
        for value in ("PRIVATE","https://","parcalar.yaml", "camera", "idf.py",
                      self.doc["shots"][1]["captions"][0][0],self.doc["shots"][0]["captions"][2][1]):
            self.assertNotIn(value,args["prompt"])
        self.assertEqual(usage["input_tokens"],154)
        self.assertEqual(usage["output_tokens"],39)
        self.assertEqual(usage["model_calls"],1)
        self.assertEqual(self.path.read_bytes(),original)
        path = self.root / "take" / "bolum.yaml"
        load(path)
        edited = read(path)
        self.assertEqual(edited["shots"][1:],self.doc["shots"][1:])
        self.assertEqual(edited["shots"][0]["captions"][2],self.doc["shots"][0]["captions"][2])
        self.assertEqual(edited["shots"][0]["captions"][0],[ANSWER["c1"]])
        self.assertEqual(edited["audio"]["mode"],"silent")
        self.assertNotIn("voicebox",edited["audio"])
        self.assertNotIn("PRIVATE",(self.root / "take" / "olcum.json").read_text())
        with self.assertRaises(ValueError):
            self.produce("take")
        self.assertEqual(self.conn.call_count,1)

    def test_cache_scope_and_refresh(self):
        self.produce("first")
        self.doc["shots"][1]["lines"][0] = "Diğer sahne"
        self.save()
        usage = self.produce("second")
        self.assertTrue(usage["cache_hit"])
        self.assertEqual([usage[k] for k in ("input_tokens","output_tokens","model_calls")],[0,0,0])
        self.assertEqual(self.conn.call_count,1)
        self.assertEqual(read(self.root / "second" / "bolum.yaml")["shots"][1]["lines"][0],
                         "Diğer sahne")
        self.doc["shots"][0]["captions"][0] = ["Neden?"]
        self.save()
        self.produce("third")
        self.produce("fourth",refresh=True)
        self.assertEqual(self.conn.call_count,3)
        cfg = read(self.config)
        for key, value in (("seed",43),("model","other:3b")):
            cfg["ollama"][key] = value
            self.config.write_text(yaml.safe_dump(cfg),encoding="utf-8")
            self.produce(key)
        self.assertEqual(self.conn.call_count,5)

    def test_invalid_results_never_become_a_draft(self):
        for result in [{},{"c1":"Tek satır."},dict(ANSWER,c3="Fazla."),
                       dict(ANSWER,c1="Yarım"),dict(ANSWER,c1="x"*104+"."),
                       dict(ANSWER,c1="Geçersiz\nsatır."),dict(ANSWER,c2=1)]:
            self.respond(result)
            with self.assertRaises(ValueError):
                self.produce("wrong")
        self.respond(ANSWER,done_reason="length")
        with self.assertRaises(ValueError):
            self.produce("wrong")
        self.assertFalse(self.cache.exists())
        self.assertFalse((self.root / "wrong").exists())

    def test_flag_risky_edits_instead_of_applying_them(self):
        self.respond(dict(ANSWER,c2="Bir pervane tersse o köşe yeterli itki üretmez."))
        self.produce("caution")
        edited = read(self.root / "caution" / "bolum.yaml")
        self.assertEqual(edited["shots"][0]["captions"][1],self.doc["shots"][0]["captions"][1])
        report = (self.root / "caution" / "karsilastirma.txt").read_text(encoding="utf-8")
        self.assertIn("Olasılık ifadesi kayboldu.",report)
        self.assertIn("üretmez.",report)
        for before, after, lang in [("Sol ön.","Sağ ön.","tr"), ("720 motor.","716 motor.","tr"),
                                    ("Hazır mı?","Hazır.","tr"), ("Może działać.","Działa.","pl")]:
            self.assertTrue(caution(before,after,lang))
        self.assertIsNone(caution("Dron devrilebilir.","Dron kayabilir.","tr"))

    def test_unknown_counts_and_settings(self):
        self.respond(ANSWER)
        usage = self.produce("missing")
        self.assertIsNone(usage["input_tokens"])
        self.assertIsNone(usage["output_tokens"])
        cfg = read(self.config)
        for changed in [dict(shot="missing"),dict(ollama={"model":"demo:cloud"}),
                        dict(ollama={"max_tokens":-1}),dict(command="ignore")]:
            with self.assertRaises(ValueError):
                prepare(self.doc,dict(cfg,**changed))
        self.assertEqual(self.conn.call_count,1)

    def test_second_lesson(self):
        shot, (_, _, prompt, schema) = prepare(read(TABLE / "bolum.yaml"),read(TABLE / "anlatim.yaml"))
        self.assertEqual(shot["id"],"hizala")
        self.assertEqual(schema["required"],["c1","c2"])
        self.assertNotIn("ESP32",prompt)
        for cap in shot["captions"]:
            cap.append("Özel.")
        with self.assertRaises(ValueError):
            prepare({"shots":[shot]},read(TABLE / "anlatim.yaml"))
