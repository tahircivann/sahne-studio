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

from tools.lesson.audio import RATE, wav_bytes
from tools.lesson.personal import private_studio, time_filter
from tools.lesson.template import public_template
from tools.lesson.voicebox import Voicebox, settings

ROOT = Path(__file__).resolve().parents[1]
PROFILE = dict(id="abc", name="Ses", sample_count=1, voice_type="cloned", updated_at="r1")
JOB = dict(id="job", profile_id="abc", engine="chatterbox", language="tr", status="completed")


class VoiceboxTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_strict_settings(self):
        for bad in [{"profile":""}, {"profile":"Ses","url":"https://example.com"},
                    {"profile":"Ses","port":-1}, {"profile":"Ses","seed":True}]:
            with self.assertRaises(ValueError):
                settings(bad)

    def test_no_default_or_ambiguous_voice(self):
        for rows in [[], [dict(PROFILE,name="Ses 2")], [PROFILE,PROFILE],
                     [dict(PROFILE,sample_count=0)], [dict(PROFILE,voice_type="preset")]]:
            with patch.object(Voicebox,"request",return_value=rows) as api:
                with self.assertRaises(ValueError):
                    Voicebox({"profile":"Ses"},self.folder)
                api.assert_called_once_with("/profiles")

    @patch("tools.lesson.voicebox.time.sleep")
    def test_poll_and_resume(self,sleep):
        sound = wav_bytes(.1*np.sin(np.arange(RATE)*.1))
        with patch.object(Voicebox,"request",side_effect=[
                [PROFILE],dict(JOB,status="generating"),JOB,sound,[PROFILE]]) as api:
            first = Voicebox({"profile":" ses "},self.folder)
            pcm = first.clip("Deneme.")
            second = Voicebox({"profile":"Ses"},self.folder)
            np.testing.assert_array_equal(pcm,second.clip("Deneme."))
            self.assertEqual(len(pcm),RATE)
            self.assertEqual([x.args[0] for x in api.call_args_list],
                             ["/profiles","/generate","/history/job","/audio/job","/profiles"])
            payload = api.call_args_list[1].args[1]
            self.assertEqual(payload,dict(profile_id="abc",language="tr",engine="chatterbox",
                                          personality=False,require_downloaded=True,seed=42,text="Deneme."))
            sleep.assert_called_once()

    def test_reject_bad_jobs(self):
        for patch_job in [dict(status="failed"),dict(profile_id="other"),dict(engine="other"),
                          dict(language="en"),dict(id="../job")]:
            with patch.object(Voicebox,"request",side_effect=[[PROFILE],dict(JOB,**patch_job)]) as api:
                speaker = Voicebox({"profile":"Ses"},self.folder)
                with self.assertRaises((ValueError,RuntimeError)):
                    speaker.clip("Deneme.")
                self.assertEqual(api.call_count,2)
        self.assertFalse(list(self.folder.iterdir()))

    def test_retime(self):
        source = dict(fps=24,frames=[0,8,90,102],texts=["Bir."])
        target = dict(source,frames=[0,8,120,132])
        effect = time_filter(source,target)
        self.assertIn("clip(N-8,0,82)*112/82",effect)
        self.assertIn("trim=end_frame=132",effect)
        for bad in [dict(texts=["Başka."]),dict(frames=[0,8,8,24]),dict(fps=30)]:
            with self.assertRaises(ValueError):
                time_filter(source,dict(target,**bad))

    def test_private_profile_not_executable(self):
        (self.folder/"proje.sahne").write_text('{"scenes":[]}',encoding="utf-8")
        (self.folder/"Studio.html").write_text("<script>window.pack={}</script>",encoding="utf-8")
        with patch("tools.lesson.personal.ROOT",self.folder):
            private_studio(self.folder,"</script><script>")
        html = (self.folder/"Studio-Ozel.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("<script>"),1)
        self.assertIn("window.privatePreset=",html)

    def test_public_template_has_no_recordings(self):
        data = (ROOT/"web"/"esp32.json").read_text(encoding="utf-8")
        self.assertNotIn("data:audio",data)
        self.assertNotIn('"voice"',data)
        self.assertEqual(json.loads(data),public_template())
