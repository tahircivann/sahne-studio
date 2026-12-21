# Blender ile mini sehpa animasyonu

[Örnek projeyi](../web/blender.sahne) indirip Sahne’de **Proje → Dosyadan aç** menüsüyle yükle. Bu adımda Blender gerekmez. WebGL 2 destekli bir tarayıcıda kamera sehpanın etrafında dönerken tabla yükselir, üç pim görünür ve tabla yuvaların üzerine iner. Sahne sekmesindeki kamera açısı, dönüş ve parça aralığı değerlerini değiştirerek sonucu önizleyebilirsin.

Modelde on dört parça bulunur. Bu, görsel anlatım örneğidir. Gerçek bir mobilyanın bağlantı ve taşıma ayrıntılarını kapsamaz.

## Yerel üretim

[Blender](https://www.blender.org/download/) ve Python 3.10+ kur. Betik Blender 4.3.2 ile doğrulandı. Depo kökünden çalıştır.

```sh
python3 tools/blender_sehpa.py --preview
```

Windows'ta `python3` yerine `py -3` kullanabilirsin. Blender bulunamazsa yürütülebilir dosyayı PATH'e ekle veya `BLENDER_BIN` ortam değişkenini ayarla. Örneğin Windows PowerShell'de kurulu sürümün yolunu kullan.

```powershell
$env:BLENDER_BIN = 'C:\Program Files\Blender Foundation\Blender 4.3\blender.exe'
py -3 tools/blender_sehpa.py --preview
```

macOS için örnek komut aşağıdadır.

```sh
BLENDER_BIN=/Applications/Blender.app/Contents/MacOS/Blender python3 tools/blender_sehpa.py --preview
```

Betik, arayüz açmadan aşağıdaki dosyaları `output/blender/` altında üretir. Başka klasör seçmek için `--out output/deneme` ekle. Yeniden çalıştırmak aynı adları günceller. Üzerinde çalıştığın dosyaları korumak için ayrı bir klasör kullan.

| Dosya | İçerik |
| --- | --- |
| `blender.sahne` | Üç düzenlenebilir sahne, kamera ve tabla hareketleri, gömülü model |
| `Sehpa.obj` | +Y yukarı, milimetre cinsinden üçgen yüzeyler ve ayrı parça grupları |
| `Sehpa.blend` | Işıklar, malzemeler, kamera, 420 karelik Blender animasyonu |
| `onizleme.png` | Yalnızca `--preview` ile üretilen 151. kare |

Sahne ve Blender aynı hareket planını kullanır. Sahne, OBJ gruplarına kendi renklerini verir. Blender ışıkları ve malzemeleri yalnızca yerel Blender çıktısında kullanılır. Karşılaştırma için 1. karede kapalı, 151. karede ayrık ve 301. karede yeniden birleşmiş modeli kontrol et. Projenin süresi 14 saniyedir.

## Video

Başlıklı ve sesli çıktı için oluşan `blender.sahne` dosyasını düzenleyicide açıp **Dışa aktar**'ı seç. Blender’daki kare biçimli animasyonu ayrı üretmek istersen aşağıdaki komutlar 420 PNG kareyi oluşturur ve FFmpeg ile sessiz MP4 dosyasına dönüştürür. Bu işlem özellikle CPU üzerinde uzun sürebilir.

```sh
blender -b output/blender/Sehpa.blend -t 2 -o '//frames/####' -F PNG -a
ffmpeg -framerate 30 -start_number 1 -i output/blender/frames/%04d.png -c:v libx264 -pix_fmt yuv420p -movflags +faststart output/blender/Sehpa.mp4
```

## Diğer model biçimleri

[Örneklerde](../examples/models) aynı taban ve pim GLB, glTF, STL ve FBX olarak yer alır. Editörün **Model yükle** düğmesi OBJ, GLB, glTF 2.0 ve STL dosyalarını tarayıcıda okur. Ayrık glTF için `montaj.gltf` ile `montaj.bin` dosyalarını aynı anda seç. Uzak bağlantılardan tampon indirilmez. glTF düğüm dönüşümleri uygulanır. Sıkıştırılmamış üçgen yüzeyler, statik konumlar ve parça adları kullanılır. Kaplama, iskelet, orijinal animasyon ve malzemeler dönüştürülmez. Sahne parçaları otomatik renklendirir.

FBX ve karmaşık modeller için yerel Python ve Blender 4.3+ ile aşağıdaki komutu kullan. Yalnızca güvendiğin dosyaları dönüştür. Blender kendi dosya bağımlılıklarını okuyabilir.

```sh
python3 tools/convert_model.py examples/models/montaj.fbx --out montaj.obj
```

Dönüştürücü aynı zamanda GLB, glTF, STL ve OBJ açabilir. Çıkış dosyasını Sahne'de **Model yükle** ile seç. Mevcut dosyanın üzerine yazılmaz. OBJ için 3 MB, 64 parça ve 45.000 üçgen sınırı geçerlidir. Düzenleyici önizlemede modeli kadraja sığdırır. OBJ üzerinde parça oranları ve konumlar korunur. STL birim ve yön bildirmediği için Z yukarı kabul edilip Y yukarı biçimine çevrilir. İkili STL standart parça adları içermez.

Örnek dosyaları yeniden üretmek için boş bir klasör kullan.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tests/export_models.py -- output/ornekler
```
