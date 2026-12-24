import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

import studio
from tools import assistant_local as assistant
from tools import portable, voice_assets


class StudioTest(unittest.TestCase):
    def test_plan(self):
        plan = dict(scenes=[dict(baslik="Giriş", sure=4, tip="type", voice="bad")])
        with patch.object(assistant.http.client, "HTTPConnection") as conn:
            response = conn.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(dict(response=json.dumps(plan)))
            out = assistant.draft("Konu ve kaynak notları")
            self.assertEqual(out["title"], "Giriş")
            self.assertNotIn("voice", out["scenes"][0])
            response.read.return_value = "?"
            with self.assertRaises(ValueError):
                assistant.draft("Konu")
        for raw in ('{}','{"scenes":[null]}','{"scenes":[{"baslik":"Konu","sure":-1}]}'):
            with self.assertRaises(ValueError):
                assistant.clean_plan(raw)

    def test_portable(self):
        html = portable.build()
        self.assertNotIn('<script src=',html)
        self.assertIn("window.pack=",html)
        self.assertIn("data:audio/mpeg;base64,",html)
        self.assertIn("const Motion=",html)

    @unittest.skipUnless(voice_assets.available(), "eSpeak NG kurulu değil")
    def test_voice(self):
        for lang,text in (("tr","Bugün yeni bir şey öğreniyoruz."),("pl","To jest kot.")):
            data=voice_assets.synthesize(text, lang)
            with wave.open(io.BytesIO(data)) as wav:
                self.assertGreater(wav.getnframes(), 0)
            if assistant.installed():
                rows=assistant.captions(data,lang)["cues"]
                self.assertTrue(rows)
                self.assertLess(rows[0]["start"],rows[0]["end"])

    @unittest.skipUnless(shutil.which("ffprobe") and studio.FF,"FFmpeg ve ffprobe gerekli")
    def test_mp4(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as output, patch.object(studio,'OUT',Path(output)):
            for w,h,fps in [(1920,1080,30),(3840,2160,60),(720,1280,60)]:
                with self.subTest(w=w,h=h,fps=fps):
                    snd=io.BytesIO()
                    with wave.open(snd,"wb") as file:
                        file.setparams((1,2,48000,0,"NONE",""))
                        file.writeframes(bytes(19200))
                    img=io.BytesIO()
                    Image.new("RGB",(w,h),"#2d5655").save(img,format="JPEG")
                    frame=img.getvalue()
                    n=fps//5
                    key=studio.new_job(n,snd.getvalue(),fps)["id"]
                    try:
                        studio.frames(key,0,(len(frame).to_bytes(4,"big")+frame)*n)
                        result=studio.finish(key)
                        info=json.loads(subprocess.check_output([
                            "ffprobe","-v","error","-show_streams","-of","json",str(Path(output)/result["file"])
                        ]))
                        video,audio=info["streams"]
                        self.assertEqual((video["width"],video["height"],int(video["nb_frames"])),(w,h,n))
                        self.assertEqual(video["avg_frame_rate"],f"{fps}/1")
                        self.assertLess(abs(float(video["duration"])-float(audio["duration"])),.01)
                        self.assertEqual(audio["codec_name"],"aac")
                    finally:
                        studio.clear(key)
        with self.assertRaises(ValueError):
            studio.new_job(15,b"",25)

    def test_film_shots_join_without_painting(self):
        # Two shots of 30 frames: the first scene is cut to 20 frames, the second runs to 45 and holds its last frame.
        with tempfile.TemporaryDirectory() as output, patch.object(studio,'OUT',Path(output)):
            shots=[]
            for i,color in enumerate(["red","blue"]):
                path=Path(output)/f"shot{i}.mp4"
                subprocess.run([studio.FF,"-v","error","-nostdin","-f","lavfi","-i",f"color=c={color}:size=1920x1080:rate=30",
                                "-t","1","-c:v","libx264","-pix_fmt","yuv420p",str(path)],check=True)
                shots.append(path.read_bytes())
            snd=io.BytesIO()
            with wave.open(snd,"wb") as file:
                file.setparams((1,2,48000,0,"NONE",""))
                file.writeframes(bytes(2*48000*65//30))
            key=studio.film_job(65,snd.getvalue(),30,720)["id"]
            try:
                with self.assertRaises(ValueError):
                    studio.clip(key,1,20,shots[0])
                studio.clip(key,0,20,shots[0])
                with self.assertRaises(ValueError):
                    studio.join(key)
                studio.clip(key,1,45,shots[1])
                result=studio.join(key)
            finally:
                studio.clear(key)
            film=Path(output)/result["file"]
            info=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",str(film)]))
            video,audio=info["streams"]
            self.assertEqual((video["width"],video["height"],int(video["nb_read_frames"])),(1280,720,65))
            self.assertEqual(video["avg_frame_rate"],"30/1")
            self.assertEqual(audio["codec_name"],"aac")
            self.assertLess(abs(float(video["duration"])-65/30),.04)
            # Frame 19 is still the first shot, frame 20 is the second and the last one holds it.
            for index,expected in [(19,(255,0,0)),(20,(0,0,255)),(64,(0,0,255))]:
                pixel=subprocess.check_output([studio.FF,"-v","error","-nostdin","-i",str(film),"-vf",f"select=eq(n\\,{index}),scale=1:1",
                                               "-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"])
                self.assertTrue(all(abs(a-b)<40 for a,b in zip(pixel,expected)),(index,tuple(pixel)))
            self.assertEqual(sorted(p.name for p in Path(output).iterdir()),sorted([result["file"],"shot0.mp4","shot1.mp4"]))
        with self.assertRaises(ValueError):
            studio.film_job(15,b"",30,1080)
