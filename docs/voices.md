# Türkçe ve Lehçe seslendirme

Sahne, bilgisayarda kurulu **eSpeak NG** programının standart Türkçe (`tr`) ve Lehçe (`pl`) seslerini kullanabilir. Bu sesler formant senteziyle çalışır. Kısa telaffuz örnekleri ve kurgu denemeleri için uygundur. Tınısı mekaniktir. Dil öğretiminde sözcükleri ve vurguları yayımdan önce o dili konuşan birine dinlet.

## Kurulum ve kontrol

- Debian ve Ubuntu üzerinde `sudo apt install espeak-ng` komutunu kullan.
- macOS üzerinde Homebrew kuruluysa `brew install espeak-ng` komutunu kullan.
- Windows üzerinde eSpeak NG dağıtımını yükle ve `espeak-ng.exe` dosyasının bulunduğu klasörü PATH'e ekle. Yeni bir terminal aç.

Kurulumu kontrol etmek için şu komutları çalıştır.

```sh
espeak-ng --version
espeak-ng --voices=tr
espeak-ng --voices=pl
```

Standart dil dosyaları `trk/tr` ve `zlw/pl` olarak görünür. Ek bir ses modeli, abonelik veya API anahtarı gerekmez. Kurulumdan sonra sentez cihazda çalışır.

## Video için WAV oluşturma

Proje dizininde şu örnekleri çalıştır. Windows'ta `python3` yerine `py -3` kullanabilirsin.

```sh
python3 tools/voice_assets.py anlatim.wav --lang tr --text "Pulu cıvatanın üzerine yerleştir."
python3 tools/voice_assets.py powitanie.wav --lang pl --speed 125 --text "Cześć! To jest kot."
python3 tools/voice_assets.py okul.wav --lang pl --input ders.txt
```

Her komut yeni bir WAV dosyası oluşturur. Mevcut dosyanın üzerine yazılmaz. Dosyayı stüdyoda ilgili sahnenin **Ses** sekmesinden yükle. Bu yöntemle tarayıcı sürümüne de kendi sesini ekleyebilirsin.

`--input` UTF-8 kodlu bir metin dosyası bekler. Gizli veya kişisel içerikleri komut satırı geçmişine kaydetmemek için bu seçeneği kullan. Metin başına 380 karakter ve 59,7 saniye sınırı vardır. Hız aralığı dakikada 100–220 sözcüktür. Varsayılan değer 150'dir.

## Haklar ve kullanım

- [eSpeak NG'nin Debian lisans bilgisi](https://metadata.ftp-master.debian.org/changelogs/main/e/espeak-ng/espeak-ng_1.52.0+dfsg-5_copyright) ve [GNU GPLv3 madde 2](https://www.gnu.org/licenses/gpl-3.0.html#section2) uyarınca programın çalıştırılması ticari amaç dahil serbesttir. Program çıktısı ancak kendi içeriği itibarıyla lisans kapsamındaki eserin parçasıysa GPL kapsamına girer. Kendi metninden standart motorla ürettiğin sıradan ses kaydı, sırf bu programı kullandığın için GPL kapsamına girmez.
- Betik eSpeak NG'yi ayrı bir süreç olarak çağırır. Programın kendisi ve sözlükleri uygulamaya dahil edilmez. Motoru ayrıca dağıtıyorsan lisansın dağıtım şartlarını kontrol et.
- Bu değerlendirme yalnızca standart formant sesleri için geçerlidir. MBROLA veri tabanlarının, özel konuşmacı kayıtlarının ve indirilen modellerin kullanım koşulları ayrıca incelenmelidir. [Piper DFKI model kartı](https://huggingface.co/rhasspy/piper-voices/blob/main/tr/tr_TR/dfki/medium/MODEL_CARD) eğitim verisinin CC BY-NC-SA 4.0 olduğunu belirtir. Ticari projelerde DFKI için ayrıca izinleri doğrula.
- Seslendirilen metnin, müziğin ve diğer kaynakların haklarını kontrol et. Yapay ses kullanıldığını izleyiciye açıkça belirt.
