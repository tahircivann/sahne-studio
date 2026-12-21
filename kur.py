"""FFmpeg kontrolü. Sistem kurulumuna dokunmadan sadece bu klasöre kurar."""
from pathlib import Path
import subprocess,sys,shutil
root=Path(__file__).resolve().parent
def ffmpeg():
    sys.path.insert(0,str(root/'.deps'))
    ff=shutil.which('ffmpeg')
    if not ff:
        try:import imageio_ffmpeg
        except ImportError:
            print("FFmpeg kurulumu için ücretsiz imageio-ffmpeg indiriliyor.",flush=True)
            subprocess.check_call([sys.executable,'-m','pip','install','--only-binary=:all:','--target',str(root/'.deps'),'imageio-ffmpeg==0.6.0'])
            import imageio_ffmpeg
        ff=imageio_ffmpeg.get_ffmpeg_exe()
    assert 'libx264' in subprocess.check_output([ff,'-hide_banner','-encoders'],text=True,errors='ignore'),'FFmpeg libx264 desteği gerektirir.'
    print("Sahne • MP4 motoru hazır.")
if __name__=='__main__':ffmpeg()
