# Sahne Studio

Sahne Studio, Türkçe anlatımlı eğitim videoları ve 3D montaj dersleri hazırlamak için yerel çalışan bir video düzenleyicisidir. Örnek projeyi açıp kamerayı döndürebilir, parçaları tek tek hareket ettirebilir ve anlatımını kaydedebilirsin.

![3D montaj düzenleyicisi ve zaman çizelgesi](docs/studio.png)

## Yapay zekâ gerektirmeyen 3D dersler

[YAML ile yeni bölüm](docs/3d-ders.md#yaml-formuyla-bölüm-başlatma) · [Parça kataloğu ve hazır çekimler](docs/katalog.md) · [Üretim kılavuzu](docs/3d-ders.md) · [ESP32 mini dron yapım notları](examples/esp32/NOTLAR.md) · [İki sahnelik şablon](examples/ders-sablonu/bolum.yaml)

Yerel araç model parçalarını, kamera hareketini, ölçülü zaman çizelgesini ve altyazıları YAML dosyalarından üretir. Python paketlerine ek olarak FFmpeg ve OpenGL 3.3 gerekir. Şablon müzikle çalışır. Kendi kayıtların için `--mode takes`, eSpeak NG ile Türkçe prova için `--mode espeak` kullan.

```sh
python -m pip install -r tools/lesson/requirements.txt
python -m tools.lesson examples/ders-sablonu/bolum.yaml --out output/deneme
python -m tools.lesson examples/esp32/bolum.yaml --mode silent --preview --out output/dron-plan
```

Yeni bir ürün için montaj adımlarını kısa bir forma yaz. Araç her adımı katalog parçaları, hazır kameralar ve hareketlerle bir çekime çevirir. [Robot araba örneği](examples/robot) koordinat veya kamera sayısı içermez.

```sh
python -m tools.lesson.start examples/robot/yeni.yaml
python -m tools.lesson.katalog
```

Stüdyoda açmak için üretilen `proje.sahne` veya `studio.yaml` dosyasını seç. Kaynak `bolum.yaml` ve `parcalar.yaml` dosyalarını tam animasyonu tekrar üretmek için sakla.

### Kodlama mülakatı videoları

`kind: kod` yazan bir bölüm aynı araçlarla kodlama sorusu videosu üretir. Grid gezinmesi anlatımla eş zamanlı oynar ve çalışan kod satırı vurgulanır. [Kılavuz](docs/kodlama.md) · [Number of Islands örneği](examples/kodlama/ada-sayisi/bolum.yaml)

```sh
python -m tools.lesson examples/kodlama/ada-sayisi/bolum.yaml --preview --out output/ada-plan
```

### Blender ile 3D film

`kind: sinema` yazan bir bölüm Blender ile haber ve hikâye filmi üretir. Kamera ve sayılar anlatımdaki cümlelere bağlıdır. [Kılavuz](docs/sinema.md) · [Yapay zekâ ve 2027 örneği](examples/yapay-zeka-2027/bolum.yaml)

### Tek sahnenin anlatımını iyileştir

Yerel Ollama modeliyle [yalnızca seçtiğin sahne için öneri al](docs/anlatim.md). `anlatim.yaml` dosyasından sahneyi, talimatı ve çıktı token sınırını seç. İlk komut çevrimdışı önizleme yapar. İkinci komut karşılaştırma, kullanım ölçümü ve sessiz bir taslak oluşturur.

```sh
python -m tools.lesson.review examples/esp32/bolum.yaml
python -m tools.lesson.review examples/esp32/bolum.yaml --out output/dron-oneri
```

[3D dersler için geliştirme sırası](docs/backlog.md)

## Orijinal animasyon ve YouTube hazırlığı

**Film** düğmesi gerçek MP4'ü gösterir. Yerel sunucuda bu ekran `output/` klasöründe ürettiğin en yeni bölümü açar. **Projede düzenle** filmin sahnelerini editöre aynı görüntüyle getirir. Sahneleri kısaltıp sıralayabilir, sesini değiştirip yeni MP4 alabilirsin. Kişisel Studio paketinde bu ekran ilk açılışta gelir. Kendi kayıtlarınla tam üretim yaparken [`--studio` seçeneğini](docs/3d-ders.md#yerel-studioda-bitmiş-videoyu-izleme) ekle. **Ses** sekmesinden ayrı müzik kanalını eklemeden tüm anlatımı WAV olarak indirebilirsin.

[Orijinal ESP32 videosu ve YouTube metinleri](https://tahircivann.github.io/sahne-studio/yayin.html) · [Yerel kayıt ve YAML kılavuzu](docs/3d-ders.md#tek-dosyadan-seslendirme)

**Şablonlar → Orijinal 3D** ile hareketli montajı, işaretleri ve pervane oklarını izle. **Düzenlenebilir taslak** kamera ve metin düzenlemek için sade bir model açar. Orijinal animasyonu kendi sesinle üretmek için yerel 3D ders aracını kullan.

Üst çubuktaki **YouTube** düğmesi MP4'ü, başlığı, açıklamayı, bölümleri, etiketleri ve sabit yorumu bir arada gösterir. **Açık proje** sekmesi yalnızca projenin şu anki halinden üretilmiş MP4'ü sunar: düzenlenmemiş film projesinde bitmiş filmi, dışa aktarmadan sonra o MP4'ü. Projeyi değiştirdiysen **Dışa aktar** ile yeni MP4 al. Dışa aktarma bitince **YouTube'a hazırla** aynı sayfayı açar. **Bitmiş film** sekmesi `output/` içindeki en yeni filmi gösterir. **MP4 indir** ve **Kapağı indir** dosyaları bilgisayarına kaydeder. Kopyalama ve TXT indirme tarayıcıda çalışır. Dosya yükleme ve yayınlama kararını YouTube Studio'da sen verirsin.

## Voicebox ile kendi sesini kullan

**Şablonlar → ESP32 ile mini dron** kartında 13 düzenlenebilir sahne var. Voicebox'ta Chatterbox Multilingual modelini kur, ardından Windows'ta `Seslendir.bat`, macOS ve Linux'ta `sh Seslendir.command` ile başla. İlk cümleyi dinleyip onayladığında program yerel MP4 ve sesli şablonunu içeren `Studio-Ozel.html` dosyasını üretir. Kaynak koddan çalıştırırken tam 3D çizim için OpenGL 3.3 gerekir.

[Voicebox kurulumu, yerel ayarlar ve diğer derslerde kullanımı](docs/voicebox.md)

## YAML ile yerel senaryo ve 3D

Üst çubukta **YAML** düğmesini aç. [Örnek yapılandırma](web/studio.yaml) üzerinden konu, kaynak notları, istemler, model, parça ölçüleri, kamera, sahne süreleri, ses ve çıktı ayarlarını yönet. **Önizle** ile incele. **Sahneyi ekle** veya **Projeye uygula** seçimini onaylayana kadar açık proje korunur.

[Kurulum, tüm alanlar ve komut satırı](docs/yaml.md) · [Deniz feneri](examples/deniz-feneri.yaml) · [Dikey sehpa montajı](examples/sehpa.yaml) · [Python dersi](examples/kodlama.yaml)

YAML düzenleme, OBJ ve JSON indirme çevrimdışı çalışır. Yerel yapay zekâ için Ollama kur ve `ollama pull qwen3:4b-instruct` çalıştır. **Senaryo üret** ve **3D üret** yerel stüdyoda açılır. Kendi dosyanı kök dizinde `studio.local.yaml` adıyla tutabilirsin.

## Konudan video

1. **Kaynaklar** adımında konu başlığını yaz. **Kaynak ara** Türkçe Vikipedi ve Crossref üzerinde arama yapar. Sonuçta Vikipedi için sürüm, Crossref için dizindeki yayın tarihi görünür. **Not veya kaynak ekle** ile kendi notunu veya HTTPS bağlantılı bir kaynak, tarih ve alıntı ekleyebilirsin. En çok 12 metni sahne olarak işaretle.
2. **Sahne planı** içinde başlık ve anlatım metnini düzenle, sıralamayı değiştir. Makale özeti seçtiğinde anlatımı kendin yaz. Karşılaştırma kutusundan ikinci bir kaynak seçebilirsin. İkinci kaynak için ayrı bir sahne açmak gerekmez. Eksik tarih ve kaynaklara, aynı birimle verilen farklı sayılara dikkat et. Yazılı sayılar, birim dönüşümleri, tarih bağlamı ve anlam çelişkileri editör kontrolü gerektirir.
3. **Fotoğraf öner** seçili başlıklarla Wikimedia Commons üzerinde arama yapar. **Öneriyi kullan** ile seçimi onayla veya **Medya seç** ile fotoğraf ya da video ara. Sonuç yoksa İngilizce bir terim dene. Doğrudan editörden de **Sahne → Medya ara** ile seçim yapabilirsin. İndirilen medya ve atıf bilgileri projeye gömülür. Videolar sessiz ve döngülü oynar. En fazla 35 MB boyutunda yerel WebM veya MP4 de kullanabilirsin. Oynatma tarayıcının codec desteğine bağlıdır.
4. **Ses ve çıktı** içinde kayıt veya kurulu motoru seç. Kendi kayıt dosyanda cümleleri sırayla oku ve aralarda birer saniye sessizlik bırak. İlk kanaldaki en uzun sessizlikler sınır olarak alınır. Dosya sınırı 35 MB ve 10 dakika, sahne başına en fazla 59 saniyedir. Yerel eSpeak NG veya isteğe bağlı Piper DFKI için aşağıdaki açıklamalara bak. Piper denemesi için `python3 ses_kur.py` çalıştır ve sunucuyu yeniden başlat. Ticari projelerde önce hakları doğrula.
5. Açık projeni yedekle. **Editörde incele** ile önizle veya **Onayla ve video üret** ile doğrudan dışa aktar. Tarayıcıda sekmeyi açık tut. SRT ve kaynak dosyasını ayrıca indir. Video otomatik paylaşılmaz.

### Taslağa devam etme ve gizlilik

Taslak ile açık proje farklı IndexedDB kayıtlarıdır. Aynı tarayıcı ve adreste **Konudan video** bölümünü açarak devam et. Yarım kalan ses sentezini yeniden başlattığında aynı motor ve aynı metin için tamamlanan sesler korunur. Başarısız render, editörden yeniden başlatılır. Tek tek kareler arasında devam edilmez. Kayıt engelliyse veya depolama alanı bittiyse taslak yalnızca o sekmede kalır. **Kaynaklar → Taslağı temizle** ile taslaktaki kayıt ve medya seçimlerini silebilirsin. Açık projenin ayrı kopyası korunur.

Aramada konu veya medya sorgusu ilgili sağlayıcılara gider. Mikrofon kaydı, yerel dosyalar ve sahne anlatımı arama sorgularına otomatik eklenmez. Yayımdan önce [Vikipedi metinlerinin koşullarını](https://creativecommons.org/licenses/by-sa/4.0/deed.tr), diğer yayınların haklarını ve Commons dosya sayfalarını kontrol et. Lisans filtresi kamu malı, CC0, CC BY ve CC BY-SA etiketleriyle sınırlıdır. Etiket yasal uygunluk garantisi vermez. Kaynak dosyasındaki atıfları yayın açıklamana ekle.

## Kanal ve kayıt

**Şablonlar** bölümünden Mavi gezegen belgeseli, Python dersi, 3D montaj veya Parkta Lehçe çizgi filmi seç. Kod örnekleri animasyon olarak gösterilir. Çizgi filmde yedi Lehçe cümle, Türkçe anlamları ve mekanik örnek sesler bulunur. [Blender mini sehpa projesi](docs/blender.md) ayrıca açılabilir.

**Ses kaydı** ile sahne metnini okuyarak kaydet. Kaydı duraklatabilir ve zaman göstergesinden takip edebilirsin. **Ses** sekmesinde ham kayıt ile işlenmiş sesi karşılaştır. Sessizlik kırpma, seviye dengeleme ve konuşurken müzik kısma ayrı ayrı kontrol edilebilir. Sesin başlangıcını değiştirdikten sonra **Süreyi eşitle** seçeneğini kullan. Dil sürümü düğmesi tüm sahnelerin anlatımını, süresini ve altyazısını ayrı saklar. Çeviri elle girilir. Projeyi indirdiğinde sesler de dosyaya eklenir.

Tarayıcı sürümü WebM, SRT, WAV ve 1280 × 720 PNG kapak oluşturur. Yerel sürüm ayrıca MP4 üretir. Hiçbir sürüm otomatik YouTube paylaşımı yapmaz. Tarayıcı verilerini silmeden önce projeyi indir.

### İsteğe bağlı yerel araçlar

- [eSpeak NG kurulum ve lisans bilgileri](docs/voices.md) Türkçe ve Lehçe ses üretimini açıklar. Kuruluysa Piper yerine bu motor kullanılır.
- Altyazı için `python3 whisper_kur.py` çalıştır ve stüdyoyu yeniden başlat. İlk kurulum internet ister. [Whisper Tiny](https://huggingface.co/Systran/faster-whisper-tiny) bilgisayarda çalışır. Ses ekledikten sonra **Whisper ile altyazı çıkar** düğmesini kullan. Yazım ve zamanları kontrol et, ardından **Tasarım** sekmesinden SRT indir.
- **Konudan video → Metinden oluştur → Ollama taslağı** ile de notlarını düzenlenebilir JSON sahnelerine dönüştürebilirsin. Model ve senaryo ayarları YAML atölyesinden alınır.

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

## 3D içe aktarma

**Sahne → 3D montaj → Model yükle** ile OBJ, GLB, glTF veya STL seçebilirsin. Ayrı bir glTF tamponu varsa .bin dosyasını da birlikte seç. FBX için [yerel dönüştürücüyü](docs/blender.md#diğer-model-biçimleri) kullan. [Örnekler](examples/models) aynı tabanı ve pimi dört dosya biçiminde gösterir.

## Geliştirme

Yerel sunucuyu tarayıcı açmadan başlatmak için proje kökünde şu komutları çalıştır.

```sh
python3 kur.py
python3 studio.py
```

| Dosya | Görevi |
| --- | --- |
| `web/recipe.js`, `web/workshop.js` | YAML doğrulama, parametrik geometri ve onaylı önizleme |
| `tools/pipeline.cjs`, `tools/assistant_local.py` | Komut satırı ve yerel Ollama bağlantısı |
| `web/producer.js`, `web/research.js` | Taslak, ses üretimi, kaynak seçimi ve karşılaştırma |
| `web/stock.js`, `web/meshio.js` | Commons medyası, klip oynatma ve 3D içe aktarma |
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

## Testler

Depo kökünden Node 20+ ve Python 3.10+ kullan. MP4 testi için Pillow, FFmpeg ve ffprobe gerekir. İsteğe bağlı ses testleri ilgili motorlar kurulduğunda çalışır.

```sh
node tests/studio.cjs
node tests/production.cjs
python3 -m unittest discover -s tests -v
```

Kesilen ses üretimi ve yeniden açma testi için jsdom 26 kuruluysa `node tests/production_flow.cjs` çalıştır. Bu test depolama ve ses motorunu taklit eder. Blender karşılaştırması için `tools/convert_model.py` ile dört örneği ayrı bir klasöre `converted_glb.obj`, `converted_gltf.obj`, `converted_stl.obj` ve `converted_fbx.obj` olarak dönüştür. Klasörü `node tests/production.cjs` komutuna son argüman olarak ver.
