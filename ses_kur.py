"""Optional Turkish preview voice. These files are not included in the ZIP."""
from pathlib import Path
import subprocess,sys,hashlib,urllib.request
root=Path(__file__).resolve().parent
def install():
    print('Piper Türkçe DFKI • Eğitim verisinin lisansı CC BY-NC-SA 4.0. Ticari projelerde kendi sesini kullan.\nhttps://huggingface.co/rhasspy/piper-voices/blob/main/tr/tr_TR/dfki/medium/MODEL_CARD')
    if input('Ücretsiz deneme sesini bu klasöre indirmek için E yazıp Enter tuşuna bas: ').strip().lower()!='e':return
    folder=root/'voices';folder.mkdir(exist_ok=True)
    subprocess.check_call([sys.executable,'-m','pip','install','--only-binary=:all:','--target',str(root/'.deps'),'piper-tts==1.9.2'])
    for suffix,digest in [('.onnx','2a1eeca0c95bbd0b941544c78f2e70403c12498f6f19a6b61c3f95aa2fed8e25'),('.onnx.json','78a1d043af1f005527a76cccdde27bd628264db66069f179631288cfc7c92094')]:
        name='tr_TR-dfki-medium'+suffix
        target=folder/name
        part=folder/(name+'.part')
        urllib.request.urlretrieve('https://huggingface.co/rhasspy/piper-voices/resolve/main/tr/tr_TR/dfki/medium/'+name,part)
        if hashlib.sha256(part.read_bytes()).hexdigest()!=digest:raise ValueError('Model farklı veya eksik, kurulum durduruldu.')
        part.replace(target)
    print("Ses kuruldu. Açık stüdyoyu kapatıp tekrar başlat.")
if __name__=='__main__':install()
