# Sahne Studio

Sahne Studio, Türkçe anlatımlı eğitim videoları ve 3D montaj dersleri hazırlamak için yerel çalışan bir video düzenleyicisidir. Örnek projeyi açıp kamerayı döndürebilir, parçaları tek tek hareket ettirebilir ve anlatımını kaydedebilirsin.

![3D montaj düzenleyicisi ve zaman çizelgesi](docs/studio.png)

## Konudan video

1. **Konudan video** ile konu başlığını gir. **Kaynak ara** başlığı Türkçe Vikipedi’ye yollar. Arama yanıt vermezse aynı başlığın maddesine bakar. Kendi notlarınla çevrimdışı da çalışabilirsin.
2. **Kaynağı oku** ile bilginin bağlamını ve güncelliğini incele. Gösterilen tarih madde sürümüne aittir. Sistem çelişki kontrolü yapmaz. Yalnız kullanacağın cümleleri seç, düzenle ve sıralarını kontrol et. Her seçili cümle bir sahne olur.
3. Kendi sesini kullanmak için tüm cümleleri sırayla tek dosyaya oku. Aralarında en az birer saniye bekle. İlk kanaldaki en uzun sessizlikler sınır olarak alınır. **Editörde incele** ile kesimleri dinle. Gerekirse ilgili sahneyi yeniden kaydet. Tek dosya sınırı 35 MB ve 10 dakika, sahne başına en fazla 59 saniyedir.
4. Yerel kurulumda eSpeak NG veya isteğe bağlı Piper DFKI seçebilirsin. Piper denemesi için `python3 ses_kur.py` çalıştır ve sunucuyu yeniden başlat. Lisans gereği bu sesi ticari videolarda kullanmadan önce ayrıca izinleri doğrula. Canlı sürüm kendi ses kaydın veya müzikli yazıyla çalışır.
5. Önce açık projeyi indir. **Onayla ve video üret** yeni projeyi açar ve varsayılan ayarlarla dışa aktarır. Tarayıcıda sekmeyi açık tut. Çıktı başarısız olursa düzenleyicideki projeden tekrar dışa aktar. SRT ve kaynak dosyası ayrı indirilir. Vikipedi metnini kullanırken [atıf ve aynı lisansla paylaşım koşullarına](https://creativecommons.org/licenses/by-sa/4.0/deed.tr) uy. Kaynak dosyasını gözden geçirip uygun atfı yayın açıklamana ekle.

## Kanal ve kayıt

**Şablonlar** bölümünden Mavi gezegen belgeseli, Python dersi, 3D montaj veya Parkta Lehçe çizgi filmi seç. Kod örnekleri animasyon olarak gösterilir. Çizgi filmde yedi Lehçe cümle, Türkçe anlamları ve mekanik örnek sesler bulunur. [Blender mini sehpa projesi](docs/blender.md) ayrıca açılabilir.

**Ses kaydı** ile sahne metnini okuyarak kaydet. Kaydı duraklatabilir ve zaman göstergesinden takip edebilirsin. **Ses** sekmesinde ham kayıt ile işlenmiş sesi karşılaştır. Sessizlik kırpma, seviye dengeleme ve konuşurken müzik kısma ayrı ayrı kontrol edilebilir. Sesin başlangıcını değiştirdikten sonra **Süreyi eşitle** seçeneğini kullan. Dil sürümü düğmesi tüm sahnelerin anlatımını, süresini ve altyazısını ayrı saklar. Çeviri elle girilir. Projeyi indirdiğinde sesler de dosyaya eklenir.

Tarayıcı sürümü WebM, SRT, WAV ve 1280 × 720 PNG kapak oluşturur. Yerel sürüm ayrıca MP4 üretir. Hiçbir sürüm otomatik YouTube paylaşımı yapmaz. Tarayıcı verilerini silmeden önce projeyi indir.

### İsteğe bağlı yerel araçlar

- [eSpeak NG kurulum ve lisans bilgileri](docs/voices.md) Türkçe ve Lehçe ses üretimini açıklar. Kuruluysa Piper yerine bu motor kullanılır.
- Altyazı için `python3 whisper_kur.py` çalıştır ve stüdyoyu yeniden başlat. İlk kurulum internet ister. [Whisper Tiny](https://huggingface.co/Systran/faster-whisper-tiny) bilgisayarda çalışır. Ses ekledikten sonra **Whisper ile altyazı çıkar** düğmesini kullan. Yazım ve zamanları kontrol et, ardından **Tasarım** sekmesinden SRT indir.
- Senaryo için Ollama kur ve `ollama pull qwen2.5:3b` çalıştır. Yerel hizmeti başlat. Başka model için sunucuyu başlatmadan önce `SAHNE_MODEL` ayarla. **Konudan video → Metinden oluştur** içinde notlarını girip **Ollama taslağı** seç. Çıktıyı kontrol etmeden projeyi değiştirme.

[Yapılacaklar ve doğrulama listesi](docs/backlog.md)

## Başlatma

Python 3.10 veya üstü ve WebGL 2 destekli güncel Chrome ya da Edge kullan. Python 3.12 önerilir.

- **Windows** için `Baslat.bat` dosyasını çalıştır.
- **macOS ve Linux** için proje dizininde `sh Baslat.command` komutunu çalıştır.

Başlatıcı, FFmpeg yoksa ilk çalıştırmada proje dizinine indirir. Tarayıcı otomatik açılmazsa [yerel stüdyoya](http://127.0.0.1:8765) git. Sunucuyu durdurmak için terminalde Ctrl+C tuşlarına bas.

## İlk video

1. **Proje → 3D montaj örneği** ile altı sahnelik cıvata dersini aç.
2. **Sahne** sekmesinde montaj adımını seç. Önizlemeyi sürükleyerek kamera açısını değiştir.
3. **Ses** sekmesinde mikrofon kaydı veya ses dosyası ekle. Dikey ya da yatay kadrajı kontrol et.
4. **Dışa aktar** ile 720p, 1080p veya 2160p çözünürlükte 30 ya da 60 fps MP4 oluştur. Çıktı `output/` klasörüne kaydedilir.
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
