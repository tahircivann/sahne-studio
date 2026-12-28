"""Build a frame-aligned edit from takes, Voicebox, offline formant speech or silence."""
import io
import math
import shutil
import subprocess
import wave

import numpy as np

from ..voice_assets import synthesize

RATE = 24000


def ffmpeg():
    binary = shutil.which("ffmpeg")
    if binary:
        return binary
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except (ImportError,RuntimeError) as exc:
        raise RuntimeError("FFmpeg veya imageio-ffmpeg gerekli.") from exc


def wav_bytes(pcm):
    stream = io.BytesIO()
    with wave.open(stream, "wb") as w:
        w.setparams((1,2,RATE,0,"NONE",""))
        w.writeframes((np.clip(pcm,-1,1)*32767).astype("<i2").tobytes())
    return stream.getvalue()


def read_pcm(raw):
    with wave.open(io.BytesIO(raw)) as w:
        if w.getsampwidth()!=2 or w.getnchannels()!=1 or w.getnframes()>60*w.getframerate():
            raise ValueError("Ses 16-bit mono PCM WAV olmalı, üst sınır 60 sn.")
        audio = np.frombuffer(w.readframes(w.getnframes()),dtype="<i2") / 32768
        rate = w.getframerate()
    if not len(audio) or np.max(np.abs(audio)) < .001:
        raise ValueError("Sessiz kayıt")
    if rate!=RATE:
        audio = np.interp(np.arange(0,len(audio),rate/RATE),np.arange(len(audio)),audio)
    return audio


def stamp(seconds):
    m,ms = divmod(round(seconds*1000),1000)
    minutes,s = divmod(m,60)
    return f"00:{minutes:02d}:{s:02d},{ms:03d}"


def plan(doc,folder,out,voice=None):
    opts = doc["audio"]
    fps = doc["render"]["fps"]
    spf = RATE//fps
    mode = opts["mode"]
    if mode=="voicebox" and voice is None:
        from .voicebox import Voicebox
        voice = Voicebox(opts.get("voicebox",{}),out.parent/".voicebox",opts.get("language","tr"))
    count = sum(len(s["captions"]) for s in doc["shots"])
    sequence, subs, notes = [], [], []
    total = 0
    for shot in doc["shots"]:
        shot["start"] = total
        shot["cues"] = []
        chunks = []
        position = round(.32*fps)
        for i,cap in enumerate(shot["captions"],1):
            text,spoken = cap[0],cap[-1]
            name = f'{shot["id"]}-{i:02d}.wav'
            if mode=="takes":
                path = (folder/"takes"/name).resolve()
                if not path.is_relative_to(folder) or path.stat().st_size>12000000:
                    raise ValueError(name)
                clip = read_pcm(path.read_bytes())
            elif mode=="voicebox":
                print(f"Voicebox • {len(subs)+1}/{count} • {name}",flush=True)
                clip = voice.clip(spoken)
                idx = np.flatnonzero(abs(clip)>.003)
                clip = clip[max(0,idx[0]-1440):idx[-1]+2400]
            elif mode=="espeak":
                clip = read_pcm(synthesize(spoken,opts.get("language","tr"),opts.get("speed",155)))
                idx = np.flatnonzero(abs(clip)>.003)
                clip = clip[max(0,idx[0]-960):idx[-1]+1440]
            else:
                clip = np.zeros(0)
            if len(clip):
                fade = min(160,len(clip)//2)
                if fade:
                    ramp = np.linspace(0,1,fade)
                    clip[:fade]*=ramp
                    clip[-fade:]*=ramp[::-1]
                gain = min(.91/max(abs(clip).max(),1e-6), .139/max(np.sqrt(np.mean(clip**2)),1e-6))
                clip *= gain
            frames = max(math.ceil(len(clip)/spf),math.ceil(max(1.3,len(text)/(opts.get("pace",17) if mode=="silent" else 17))*fps))
            end = position+frames
            a,b = (total+position)/fps,(total+end)/fps
            subs.append(f"{len(subs)+1}\n{stamp(a)} --> {stamp(b)}\n{text}\n")
            shot["cues"].append(dict(start=position/fps,end=end/fps,text=text))
            notes.append(f"{stamp(a)}  {name}  {text}")
            chunks.append((position*spf,clip))
            # A shot may ask for extra silence after a sentence: pauses: [0, .8]
            rest = round(dict(enumerate(shot.get("pauses",[]),1)).get(i,0)*fps)
            position=end+rest+round(opts.get("gap",.23)*fps)
        length = end+rest+round(.52*fps)
        if length>60*fps or total+length>600*fps:
            raise ValueError("Sahne 60 sn, bölüm 600 sn sınırını aşamaz.")
        track = np.zeros(length*spf,dtype=np.float32)
        for pos,clip in chunks:
            track[pos:pos+len(clip)]=clip
        shot["frames"] = length
        shot["wav"] = wav_bytes(track)
        sequence.append(track)
        total+=length
    doc["frames"] = total
    (out/"altyazi.srt").write_text("\n".join(subs),encoding="utf-8")
    (out/"okuma.txt").write_text("\n".join(notes)+"\n",encoding="utf-8")
    (out/"anlatim.wav").write_bytes(wav_bytes(np.concatenate(sequence)))


def mix(doc,out,web):
    seconds = doc["frames"]/doc["render"]["fps"]
    volume = doc["audio"].get("music",0)
    args = [ffmpeg(),"-v","error","-nostdin","-i",str(out/"anlatim.wav")]
    filters = "[0:a]highpass=f=82,lowpass=f=10000,acompressor=threshold=0.16:ratio=2:attack=10:release=100:makeup=1.4,aresample=48000[voice]"
    if volume:
        args += ["-stream_loop","-1","-i",str(web/"tema.mp3")]
        filters += (f";[1:a]volume={volume},afade=t=in:d=0.8,afade=t=out:st={max(0,seconds-2.2)}:d=2.2[theme]"
                    ";[voice][theme]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.92:latency=1[m]")
    else:
        filters += ";[voice]anull[m]"
    subprocess.run(args+["-filter_complex",filters,"-map","[m]","-ar","48000","-ac","2",
                         "-c:a","aac","-b:a","160k",str(out/"ses.m4a")],check=True)


def music_copy(doc,out,web):
    """Reuse the completed video stream, keeping all cue timings unchanged."""
    volume = doc["audio"].get("music",0)
    seconds = doc["frames"]/doc["render"]["fps"]
    args = [ffmpeg(),"-v","error","-nostdin","-i",str(out/"bolum.mp4")]
    if volume:
        args += ["-stream_loop","-1","-i",str(web/"tema.mp3"),"-map","0:v","-map","1:a",
                 "-af",f"volume={volume},afade=t=in:d=0.8,afade=t=out:st={max(0,seconds-2.2)}:d=2.2",
                 "-c:a","aac","-b:a","160k","-t",str(seconds)]
    else:
        args += ["-an"]
    subprocess.run(args+["-c:v","copy","-movflags","+faststart",str(out/"dublaj.mp4")],check=True)
