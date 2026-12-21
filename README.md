# Sahne Studio

Sahne Studio, Türkçe anlatımlı eğitim videoları ve 3D montaj dersleri hazırlamak için yerel çalışan bir video düzenleyicisidir. Örnek projeyi açıp kamerayı döndürebilir, parçaları tek tek hareket ettirebilir ve anlatımını kaydedebilirsin.

![3D montaj düzenleyicisi ve zaman çizelgesi](docs/studio.png)

## Başlatma

Python 3.10 veya üstü ve WebGL 2 destekli güncel Chrome ya da Edge kullan. Python 3.12 önerilir.

- **Windows** için `Baslat.bat` dosyasını çalıştır.
- **macOS ve Linux** için proje dizininde `sh Baslat.command` komutunu çalıştır.

Başlatıcı, FFmpeg yoksa ilk çalıştırmada proje dizinine indirir. Tarayıcı otomatik açılmazsa [yerel stüdyoya](http://127.0.0.1:8765) git. Sunucuyu durdurmak için terminalde Ctrl+C tuşlarına bas.

## İlk video

1. **Proje → 3D montaj örneği** ile altı sahnelik cıvata dersini aç.
2. **Sahne** sekmesinde montaj adımını seç. Önizlemeyi sürükleyerek kamera açısını değiştir.
3. **Ses** sekmesinde mikrofon kaydı veya ses dosyası ekle. Dikey ya da yatay kadrajı kontrol et.
4. **Dışa aktar** ile 720p veya 1080p MP4 oluştur. Çıktı `output/` klasörüne kaydedilir.
5. Düzenlenebilir bir kopya için **Proje → Projeyi indir** seçeneğini kullan.

Diğer örnekler için `Sehpa.sahne`, `Sehpa.obj`, `ornek.json` ve `3D-montaj.json` dosyalarına bak. Ayrıntılar [kullanım kılavuzunda](BASLA.txt).

## Geliştirme

Yerel sunucuyu tarayıcı açmadan başlatmak için proje kökünde şu komutları çalıştır.

```sh
python3 kur.py
python3 studio.py
```

| Dosya | Görevi |
| --- | --- |
| `web/app.js` | Zaman çizelgesi, proje yönetimi, ses ve dışa aktarma |
| `web/engine.js` | Canvas sahneleri, grafikler ve dünya animasyonu |
| `web/model.js` | WebGL 2, OBJ içe aktarma ve montaj hareketleri |
| `web/index.html`, `web/style.css` | Düzenleyici arayüzü |
| `studio.py` | Yerel sunucu, FFmpeg ve isteğe bağlı Piper |
| `tools/portable.py` | Tek dosyalık HTML sürümünün oluşturulması |

`python3 tools/portable.py` komutu kaynaklardan `Sahne-3D.html` dosyasını üretir. Bu sürüm tarayıcıda WebM kaydeder. MP4 ve yerel yapay ses için sunuculu sürümü kullan. Windows'ta Python komutları için `py -3` kullanabilirsin.

## Sınırlar ve kaynaklar

- Proje başına 80 sahne ve 10 dakika çıktı desteklenir. OBJ içe aktarma sınırları 3 MB, 45.000 üçgen ve 64 parçadır.
- Proje dosyaları eklediğin sesleri ve görselleri içerebilir. Kişisel projeler, yerel bağımlılıklar ve render çıktıları Git dışında tutulur.
- Piper ile Türkçe deneme sesi isteğe bağlıdır. [DFKI model kartı](https://huggingface.co/rhasspy/piper-voices/blob/main/tr/tr_TR/dfki/medium/MODEL_CARD) eğitim verisinin CC BY-NC-SA 4.0 lisansını belirtir. Ticari projelerde kendi sesini veya uygun kullanım haklarına sahip bir kaydı tercih et.
- [Manrope yazı tipi lisansı](web/OFL.txt) ve [Natural Earth](https://www.naturalearthdata.com/) harita verileri kullanılır.

## İlk prototip

[Prototip klasörü](prototype/OKU.txt) eğri bina çizimini, görsel arama animasyonunu, arşiv kartını ve eski JSON biçimiyle çalışan komut satırı araçlarını içerir. Bu sürümü denemek için `prototype/Studyo.html` dosyasını aç.

- `prototype/render.cjs` Playwright ve FFmpeg ile prototipin sahnelerini MP4 olarak oluşturur.
- `prototype/planla.cjs` isteğe bağlı olarak notları OpenAI API üzerinden senaryoya dönüştürür. Bu işlem ücretli olabilir. Anahtarı yalnızca ortam değişkeninde sakla.

Yeni geliştirmeler için kök dizindeki Python sunucusunu ve `web/` kaynaklarını kullan.
