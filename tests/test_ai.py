import json
import unittest
from unittest.mock import patch

from tools import assistant_local as ai


class LocalGenerationTest(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "task": "script",
            "ollama": {"model": "qwen3:4b-instruct", "temperature": 0.1, "seed": 12, "threads": 2},
            "brief": {"topic": "Pętla", "notes": "Tekrar", "language": "Polski", "types": ["code"],
                      "system": "Ders", "count": 1, "seconds": 7.5}
        }
        self.script = {"title": "Python", "scenes": [
            {"baslik": "Kod", "tip": "code", "metin": "Wynik", "speech": "Policz", "code": "print(2+3)",
             "result": "5", "voice": "untrusted", "obj": "ignore"}
        ]}

    @patch.object(ai.http.client, "HTTPConnection")
    def test_loopback_schema_and_recovery(self, conn):
        response = conn.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps({"response": json.dumps(self.script)}).encode()
        scene = ai.request(self.payload)["scenes"][0]
        self.assertEqual((scene["sure"], scene["result"]), (7.5, "5"))
        self.assertNotIn("voice", scene)
        self.assertNotIn("obj", scene)
        conn.assert_called_once_with("127.0.0.1", 11434, timeout=240)
        sent = json.loads(conn.return_value.request.call_args.args[2])
        self.assertIn("Pętla", sent["prompt"])
        self.assertIn("Tekrar", sent["prompt"])
        self.assertIn("Polski", sent["system"])
        self.assertEqual(sent["options"]["num_thread"], 2)
        self.assertEqual(sent["options"]["seed"], 12)
        self.assertEqual(sent["format"]["properties"]["scenes"]["maxItems"], 1)
        for data in (b"?", b'{"response":"bad"}', b'{"done_reason":"length"}', b'{"response":"{}"}'):
            response.read.return_value = data
            with self.assertRaises(ValueError):
                ai.request(self.payload)
        response.status = 404
        with self.assertRaisesRegex(ValueError, "ollama pull"):
            ai.request(self.payload)
        conn.return_value.request.side_effect = ConnectionRefusedError()
        with self.assertRaisesRegex(ValueError, "ollama serve"):
            ai.request(self.payload)

    @patch.object(ai, "generate")
    def test_approval_inputs(self, generate):
        generate.return_value = self.script
        self.payload["brief"]["count"] = 2
        with self.assertRaisesRegex(ValueError, "sahne sayısı"):
            ai.request(self.payload)
        self.payload["brief"]["count"] = 1
        self.script["scenes"][0]["tip"] = "globe"
        with self.assertRaises(ValueError):
            ai.request(self.payload)
        part = dict(name="Kare", shape="box", size=[2, 1, 2], at=[0, .5, 0])
        generate.return_value = {"parts": [dict(part, command="ignored")]}
        payload = {"task": "model", "brief": {"prompt": "Kutu", "max_parts": 1, "shapes": ["box"]}}
        self.assertEqual(ai.request(payload), {"parts": [part]})
        for parts in ([], [part, part], [dict(part, size=[1, 0, 1])], [dict(part, at=[0, True, 0])],
                      [dict(part, shape="sphere")], [dict(part, shape="script")]):
            generate.return_value = {"parts": parts}
            with self.assertRaises(ValueError):
                ai.request(payload)

    @patch.object(ai.http.client, "HTTPConnection")
    def test_invalid_settings_never_send_notes(self, conn):
        for options in ({"model": "a:cloud"}, {"model": "https://host"}, {"seed": True}, {"timeout": -1}):
            with self.assertRaises(ValueError):
                ai.request(dict(self.payload, ollama=options))
        conn.assert_not_called()
