# Montaj videosu üretim kılavuzu

Bir defa kur. Her bölüm için iki YAML dosyasını değiştir. Görüntüyü matematiksel şekillerden oluşturan araç, kurulumdan sonra ağ bağlantısı, yapay zekâ modeli, abonelik veya API anahtarı istemez. Ses seçimini de sen yaparsın.

## İlk deneme

1. ZIP dosyasını aç. Terminali `tools` ve `examples` klasörlerini içeren dizinde aç. Python 3.11 veya 3.12 kullan. Windows'ta gerekirse `python` yerine `py -3` yaz.
2. [FFmpeg](https://ffmpeg.org/download.html) kur ve `ffmpeg -version` ile kontrol et. Prova sesi istersen ayrıca [eSpeak NG](https://github.com/espeak-ng/espeak-ng/releases) kur. `espeak-ng --version` komutu çalışmalı.
3. Python paketlerini tercihen bir sanal ortamda kur. İlk indirme için internet gerekir. Çizim OpenGL 3.3 kullanır. Linux'ta EGL ve Mesa ile CPU üzerinde de çalışır.

```sh
python -m pip install -r tools/lesson/requirements.txt
python -m tools.lesson examples/ders-sablonu/bolum.yaml --out output/ilk
```

Bu komut eSpeak olmadan iki sahnelik sehpa videosu üretir. `output/ilk/bolum.mp4` dosyasını izle. Aynı klasöre tekrar yazılmaz. Her denemeye yeni bir ad ver. İlk pilotta Linux, Python 3.12, ModernGL 5.12, Mesa llvmpipe ve FFmpeg kullanıldı.

## YAML formuyla bölüm başlatma

[`yeni.yaml`](../examples/ders-sablonu/yeni.yaml) dosyasının kopyasına ürün, sürüm, parça listesi, kaynak, açılış sorusu, güvenlik uyarısı ve cevabı gir. `template` alanında `ders-sablonu` veya `esp32` seç. İlk deneme için örneği olduğu gibi çalıştırabilirsin.

```sh
python -m tools.lesson.start examples/ders-sablonu/yeni.yaml
python -m tools.lesson episodes/ilk-sehpa/bolum.yaml --check
```

Araç çevrimdışı çalışır. `episodes/<id>/` klasörüne üç sahnelik `bolum.yaml`, şablonun modeli `parcalar.yaml`, [anlatım ayarları](anlatim.md) için `anlatim.yaml` ve `kontrol.txt` yazar. Her bölüm için yeni bir `id` kullan. Mevcut klasör korunur. `target_seconds` kontrol listesinde bir hedeftir. Gerçek süre anlatıma göre hesaplanır. Ürüne uygun modeli ve ara montaj adımlarını tamamla.

Yeni bir ürün için `template` yerine kendi `model` dosyanı ve `steps` listesini yaz. Bu durumda her montaj adımı hazır kamera, hareket ve etiketlerle bir çekim olur. Koordinat veya kamera sayısı yazılmaz. Örnek ve alanlar için [parça kataloğu ve hazır çekimler](katalog.md) sayfasına bak.

```sh
python -m tools.lesson.start examples/robot/yeni.yaml
```

## ESP32 bölümünü yeniden üretme

```sh
python -m tools.lesson examples/esp32/bolum.yaml --check
python -m tools.lesson examples/esp32/bolum.yaml --preview --out output/dron-plan
python -m tools.lesson examples/esp32/bolum.yaml --dub --out output/dron-01
```

- `--check` YAML, referanslar, görünür gruplar ve OBJ sınırlarını denetler. Elektrik bağlantılarının veya iddiaların doğruluğunu ölçmez.
- `--preview` her sahnenin yaklaşık yüzde 83'ündeki kareyi, kapak görselini, sesi ve düzenlenebilir dosyaları üretir. Hareketlerin tamamı için MP4'ü izle.
- `--assets` OpenGL ve FFmpeg gerektirmeden proje, model, okuma metni ve altyazı çıkarır.
- `--height 720` hızlı video denemesi içindir. Son çıktı 1080p olabilir. Hız seçenekleri 24, 25, 30 ve 60 fps.
- `--dub` aynı karelerden, aynı süreli, anlatımsız bir kopya ekler. Müzik sıfırsa kopyada ses kanalı yoktur.
- `--mode silent` seslendirme kullanmaz. Okuma süresini yazının uzunluğundan tahmin eder. Müzik seviyesini `audio.music` ile ayarla. Bu modda sürelerin değişmesi normaldir.

## Tek dosyadan seslendirme

Bir WebM veya MP4 kaydının sesini tam 3D görüntülerle kullanabilirsin. WAV, MP3, FLAC ve M4A da desteklenir. Ses dosyanı proje dışında veya Git'in izlemeyeceği `episodes/` klasöründe tut. [Zaman örneği](../examples/ders-sablonu/zaman.yaml) yaklaşık 12 saniyelik bir kayda göre hazırlanmıştır.

```sh
python -m tools.lesson examples/ders-sablonu/bolum.yaml --recording episodes/kayit.webm --timing examples/ders-sablonu/zaman.yaml --out output/kayit-01
```

Her satırda sahne kimliğini, başlangıç saniyesini ve her altyazının başlangıç ve bitiş saniyelerini yaz. Tüm sayılar kaydın başına göredir. İlk sahne 0'da başlar. Son sahne kayıtla biter. Çakışan veya eksik aralıklar reddedilir. Zamanlar elle belirlenir. Ses hızını değiştirmeden hareketler yeniden çizilir. Araç ilk ses kanalını kullanır ve ayrıca fon müziği eklemez. Müzik kaydın içindeyse korunur. Altyazı metnini `bolum.yaml` ile kaydına göre düzenle.

`--preview` ile önce görüntüleri ve altyazıları denetleyebilirsin. Kayıt içeren proje, video ve WAV dosyalarını özel tut. Görüntüyü oluşturmak için FFmpeg ve OpenGL gerekir.

## Yerel Studio'da bitmiş videoyu izleme

```sh
python -m tools.lesson examples/esp32/bolum.yaml --mode silent --studio --out output/dron-studio
```

Tam üretime `--studio` eklersen aynı klasöre `Studio-Ozel.html` yazılır. Yerel kayıtla `--recording` ve `--timing` de kullanılabilir. HTML'yi video, kapak ve altyazıyla birlikte sakla. HTML'yi tarayıcıda açtığında **Film** ekranı gerçek MP4'ü oynatır. İnternet, sunucu veya ekran kartı hızlandırması gerektirmez. Video dosyasının adı değiştiyse **Yerel video seç** ile aç. Elle seçilen dosyaya başka bir videonun bölüm zamanları uygulanmaz.

**Taslağa geç** düzenlenebilir modeli açar. Her bölüm kendi yerel taslağını kullanır. **Film** düğmesi çıktıya geri döner. Taslağın kamera ve yazı değişiklikleri bitmiş MP4'ü değiştirmez. Montaj hareketleri ve işaretleri koruyarak yeni çıktı almak için kaynak YAML'dan yeniden çiz.

### Filmi proje olarak düzenleme

Her tam üretim, çıktı klasörüne `film.sahne` dosyasını da yazar. Bu projede her sahne, bitmiş filmin o çekimini tam ekran oynatan bir **Film sahnesi** olur. Anlatım ve altyazı zamanları sahneyle birlikte gelir. Sahneleri kısaltabilir, taşıyabilir, silebilir, sesini yenileyebilir ve **Dışa aktar** ile yeni MP4 alabilirsin. Çekim sahneden kısaysa son karede durur. Ekrandaki yazılar ve 3D hareketler filmin bir parçasıdır. Bunları değiştirmek için bölümü YAML'dan yeniden çiz.

Yerel sunucuda (`Baslat.command`) **Film** ekranı `output/` altındaki en yeni bölümü açar. Birden fazla bölüm varsa üstteki listeden seç. **Projede düzenle** projeyi editöre yükler. Aynı projeler **Şablonlar** penceresinde *Film sahneleri* kartı olarak da görünür. Bu özellik gelmeden önce üretilmiş bir klasör için projeyi sonradan oluşturabilirsin.

```sh
python -m tools.lesson.film output/dron-01
```

Film projesi bölümün YouTube başlığını, açıklamasını ve etiketlerini de taşır. Sahne adları YouTube bölüm adlarıdır. Bir sahneye kendi sesini kaydettiğinde **Otomatik ses düzenleme** açılır: kayıt temizlenir ve diğer sahnelerin seviyesine yükseltilir (en fazla +24 dB). Bütün sahneler film çekimiyse ve ilerleme çizgisi veya geçiş eklenmediyse **Dışa aktar** kareleri yeniden çizmez. FFmpeg çekimleri yeni sesle birleştirir. 5 dakikalık 1080p bir bölüm yaklaşık 25 saniyede hazır olur.

Yerel sunucuda kaydettiğin ya da yüklediğin her ses, tarayıcıya ek olarak bölüm klasörüne de yazılır: `output/<bölüm>/takes/sahne-03-20261224-161933.webm`. Hiçbir kayıt silinmez veya üzerine yazılmaz. Liste `takes/kayitlar.json` dosyasındadır. Tarayıcıdaki proje değişse bile **Projede düzenle** filmi açtığında her sahnenin en yeni kaydı geri gelir. Filmi olmayan projelerin kayıtları `output/proje-<ad>-<kod>/takes/` içinde durur. `output/` git'e girmez, kayıtların bilgisayarında kalır.

**Ses → Tüm anlatımı indir · WAV** tüm sahneleri aynı zaman çizelgesiyle tek bir ses dosyasına kaydeder. Studio'nun ayrı müzik kanalını eklemez. Bir kaydın içine önceden karışmış müzik bu işlemde ayrılmaz. Yeni çekimlerde temiz mikrofon kaydını sakla. Otomatik düzenleme kısa sayısal kesintileri yakındaki ses örüntüsünden onarmayı dener. Ham kayıt korunur.

## YouTube için hazırlık

Tam video üretildiğinde `YouTube.html` dosyasını çıktı klasöründen aç. Yerel Studio'da aynı sayfa **YouTube → Bitmiş film** sekmesinde açılır. Oradaki **MP4 indir** filmi klasör adıyla indirir, örneğin `dron-01.mp4`. İstersen bölümün yanına [yayin.yaml](../examples/esp32/yayin.yaml) ekleyerek başlık, açıklama, etiketler, sabit yorum, kaynak adları ve bölüm adlarını tanımla. Sahne isimleri ve süreleri yeni çizimden alınır. `reference` yalnızca yayımlanmış örnek videonun karelerini belirtir. Yeni videoların zamanlarını etkilemez.

### Shorts

`yayin.yaml` içine `shorts` listesi eklersen bölümle birlikte dikey Shorts videoları da üretilir. Her Short, bölümdeki art arda gelen tam sahnelerden oluşur ve en fazla 180 saniye olabilir.

```yaml
shorts:
  - shots: [giris, komsu]          # bölümdeki sırayla, art arda
    title: "Number of Islands: Bu matriste kaç ada var?"   # en fazla 100 karakter
    hook: "Bu matriste\nkaç ada var?"   # üstteki büyük yazı, en fazla 2 satır
    description: Hangi hücreler aynı adadır?   # sonuna #Shorts ve hashtags eklenir
    cta: "Tam çözüm: Number of Islands"   # alttaki çağrı; boş bırakılabilir
```

Videolar 1080 × 1920 boyutunda üretilir. Üstte hook ve sahne adı, ortada sahnenin görüntüsü, altta büyük altyazılar yer alır. Ses bölümden alınır. Dosyalar `output/<klasör>/shorts/01-giris.mp4` gibi adlarla kaydedilir. **YouTube → Bitmiş film** sekmesinde ve bu filmden açılan projede her Short için önizleme, **MP4 indir**, başlık ve açıklama kopyalama bulunur. YouTube Studio'da her birini ayrı video olarak yükle. Video 3 dakikadan kısa ve dikey olduğu için Shorts olarak görünür.

Studio'da sahneleri kendi sesinle kaydettiysen Shorts da senin sesini kullanır. Her sahne için `output/<klasör>/takes/` içindeki en yeni kayıt alınır. Studio filmi projede açarken de aynı kaydı seçer. Kayıt Studio'daki gibi temizlenir ve ses seviyesi bölümün anlatımına eşitlenir. Sahne kaydın kadar sürer; kayıt görüntüden uzunsa son kare bekler. Altyazılar senin okumana göre yeniden zamanlanır: kaydın aynı cümlelerin Voicebox okumasıyla (`anlatim.wav`) ses özelliklerinden hizalanır ve her cümle geçişi en yakın duraklamaya oturtulur. Bu işlem yereldir ve internet gerekmez. Kayıt olmayan sahnelerde bölümün sesi kalır. YouTube penceresinde kendi sesinle üretilen Shorts **Kendi sesin** etiketiyle görünür.

Bitmiş bir klasörün Shorts videolarını bölümü yeniden çizmeden üretmek için (yeni kayıt aldıktan sonra da bunu çalıştır):

```bash
python -m tools.lesson.shorts examples/kodlama/ada-sayisi/bolum.yaml output/ada-sayisi
```

Sayfada video değiştiğinde yeni süreye uygun `bolumler.txt` dosyasını açabilirsin. Her satırda dakika ve saniyeden sonra bir boşluk ve bölüm adı olmalı. Açıklamayı kopyalarken en az 10 saniyelik bölümler kullanılır. Değişiklikleri saklamak için metinleri indir. YouTube hesabına bağlantı veya otomatik yükleme yapılmaz.

Kaynak koddan Pages sürümünü hazırlamak için `python -m tools.lesson.publish`, ardından `python tools/portable.py` çalıştır. `dist/yayin.html` ve `Sahne-3D.html` (adı `index.html` olacak) ile aynı dizine genel sesli `ESP32-Dron.mp4`, `ESP32-Kapak.jpg` ve `ESP32-TR.srt` koy. Tek başına editör HTML'si 3D videoyu içermez. Yerel sunucuda aynı üç dosya `web/` altından okunabilir.

## Kendi sesini kullanma

Voicebox'ta klon profilin varsa [yerel seslendirme kılavuzunu](voicebox.md) kullan. Kendi kayıtlarını doğrudan eklemek için aşağıdaki adımları izle.

1. Önce `--assets --mode silent` ile `okuma.txt` dosyasını üret. Dosyada her cümlenin kayıt adı vardır.
2. `bolum.yaml` ile aynı dizine `takes` klasörü aç. Her cümleyi dosyada belirtilen adla, örneğin `takes/giris-01.wav` olarak kaydet. 16 bit, tek kanallı PCM WAV kullan. Ortam gürültüsünü ve uzun boşlukları kayıtta azalt. Her sahnenin tüm cümleleri toplamda 60 saniyeye sığmalı.
3. Komuta `--mode takes` ekle. Ses dosyaları farklı uzunlukta olabilir. Araç sahne sürelerini, altyazıları ve bölüm işaretlerini kayıtlara uyarlar. Eksik kaydı yapay sesle doldurmaz. Aynı Türkçe metni seslendirmeye dikkat et.
4. Tek parça kayıt tercih ediyorsan `dublaj.mp4` dosyasını bir video editörüne al. `okuma.txt` ve gömülü altyazıyı izleyerek konuş. Bu yöntemde mevcut zaman çizelgesi sabittir.

## Anlatımı tek sahne üzerinde düzenleme

[Anlatım kılavuzundaki](anlatim.md) iki komutla önce yerel modele gönderilecek metni gör, ardından seçili sahne için öneri al. `anlatim.yaml` içindeki `shot` alanı çekimin `id` değerini kullanır. Kaynak dosyaların korunur. Önerileri kontrol ettikten sonra ses provasına geç.

## Yeni bölüm standardı

`examples/ders-sablonu` dizinini örneğin `episodes/lamba` olarak kopyala. Kişisel bölümlerin için Git dışında tutulan `episodes/` ve `output/` dizinlerini kullan.

| Adım | Karar | Kontrol |
| --- | --- | --- |
| 1. Soru | İzleyicinin en sık yapacağı hatayı sor. | Son sahnede aynı sorunun cevabı görüntüden okunuyor mu? |
| 2. Kapsam | Bir ürün, kart revizyonu ve yazılım sürümü seç. | Birbiriyle uyumsuz iki sürümün bilgileri birleşmiş mi? |
| 3. Parça listesi | Parça, adet, yön ve kaynak kaydet. | Parçanın hangi yüzü ön, neresi yukarı? |
| 4. Model | Tekrarlanan parçayı bir kez çiz, ayrı adımları gruplara böl. | Bir kolu düzeltince diğer kollar da güncelleniyor mu? |
| 5. Montaj | Bir çekimde bir ana işlem göster. | Önceki adımda takılmış bir parça nedensiz kayboluyor mu? |
| 6. Durma koşulu | Hangi bulguda işlemin duracağını anlat. | Güç, ısı, kesici veya hareketli parçalar için güvenli durum açık mı? |
| 7. Kontrol | Gerçek ölçüm ile temsili anlatımı ayır. | Denenmemiş bir sonucu olmuş gibi sunuyor musun? |
| 8. Yayın | Telefon boyutunda izle, sesi dinle ve kaynakları aç. | Harfler, oklar, süre, yazım, kullanım hakları ve kişisel veriler uygun mu? |

### parcalar.yaml

`palette` renk adlarını, `library` tekrar kullanılabilen parça dizilerini, `assembly` ise yerleşimi içerir. `unit` ile mm, cm veya m seç. Ölçüler bu birimdedir. +Y yukarı. Üstten bakınca +X sağa, −Z öne gider. Bir parçanın `at` alanı merkezini, `rotation` dereceyle X, Y, Z dönüşünü belirtir. Dönüşler üst nesneden miras alınır. `group` ile birlikte hareket edecek öğeleri seç. `anchor` tekil bir işaret noktasıdır.

| Şekil | Alanlar |
| --- | --- |
| box | `size: [genişlik, yükseklik, derinlik]` |
| cylinder | Aynı ölçüler ve Y ekseni, isteğe bağlı `bevel` ve `segments` |
| arc | Dış çap, yükseklik ve radyal kalınlık. `range: [-90, 90]` yarım halka oluşturur. |
| rod | `start`, `end` ve `diameter` ile iki nokta arasında çubuk veya kablo |
| wire | `points` ve `diameter` ile birden çok noktadan geçen kablo |
| blade | Uzunluk, kalınlık ve en. `twist` yönü belirler. Bu görsel bir geometridir. |
| use | Kütüphane anahtarı veya `elektronik/motor@1` gibi sürümlü katalog parçası. Parametreler `with` ile verilir. Her örneğe farklı konum ve dönüş verilebilir. |

`count` ve `step` bir öğeyi sıra veya ızgara halinde, `around` ise Y ekseni çevresinde kopyalar. `on` öğeyi bir işaretin konumuna koyar. Tek satırdan dört masa ayağı için [sehpa parçalarına](../examples/ders-sablonu/parcalar.yaml) bak. Katalog biçimi, parça listesi ve sürüm kuralı [katalog sayfasındadır](katalog.md). Güvenilir dosyalar kullan. Model tanımında komut çalıştırılmaz. İfadeler yalnızca dört işlem ve birkaç matematik fonksiyonu kabul eder.

### bolum.yaml

- `model` kaynak dizindeki şekil dosyasıdır. `sources` adlandırılmış kaynak bağlantılarıdır. Doğrulama bağlantıların içeriğini indirmez.
- `stages` birlikte görünen grup listelerini adlandırır. Her sahnede `stage` ile bu adlardan birini veya doğrudan bir listeyi seç.
- `shots` sıralı çekimlerdir. Her çekimde benzersiz `id`, `section`, en fazla iki satırlı `title`, 1–5 maddeli `lines`, `camera`, `captions`, `refs` ve `stage` bulunur. Kod alanında en fazla dört satır kullanılabilir. Listeyi bu durumda üç maddeyle sınırla. `code` yalnızca ekranda gösterilir.
- `camera` bir veya iki satır alır. Sıra yatay açı, yükseliş, dikey görüş alanının model biriminde yüksekliği, hedef X, Y, Z. İki satır arasında kamera yumuşak geçiş yapar. Üst görünüş için ilk iki değer 0 ve 90. Sayılar yerine `genel`, `yakin`, `ustten` gibi [hazır bir kamera](katalog.md#hazır-kameralar) ve `target` yazılabilir.
- `shifts` sabit açılımı, `moves` ise montaj hareketini tanımlar. `moves` içinde `yerine-otur` ve `cikar` adları, sabit açılım için `explode: dikey` kullanılabilir. `from` başlangıç farkıdır. `interval: [0.2, 0.8]` çekimin yüzde 20'sinden yüzde 80'ine kadar parçayı hedefine taşır. Sahnedeki `spin` saniye başına görsel tur sayısıdır. Parça üzerinde `spin: -1` veya `1` ile Y ekseninde yön belirlenir.
- `labels` içindeki `target` işaret adı veya XYZ noktasıdır. `at` yazının 1920 × 1080 tasarım düzlemindeki konumudur. Yazılmazsa konum otomatik seçilir. `after` 0 ile 1 arasında çıkış zamanıdır. `arrow` üstten görünümde cw veya ccw yönünü gösterir.
- `render` içinde `footer`, `background`, `grid` ve `reveal` ile alt yazı, arka plan, ızgara ve madde hızı seçilir.
- `captions` içindeki her liste tek cümledir. İlk alan izleyicinin okuyacağı metin, isteğe bağlı ikinci alan eSpeak telaffuzudur. Örnek `["ESP32 kartı hazır.", "E se pe otuz iki kartı hazır."]`. `refs` o çekime dayanak olan kaynak adlarını içerir.

### Dosyaları hangi programda açacağım?

| Çıktı | İşlev |
| --- | --- |
| bolum.mp4 ve dublaj.mp4 | Tam animasyon. Altyazılar görüntüye işlenir. SRT aynı dilde açılırsa iki kez görünebilir. |
| plan.jpg ve kapak.jpg | Çekimlerin toplu önizlemesi ve 1280 × 720 kapak |
| anlatim.wav ve ses.m4a | Tek başına anlatım ve müzikli miks |
| okuma.txt, altyazi.srt, bolumler.txt | Kayıt listesi, zamanlanmış altyazı ve YouTube bölüm başlıkları |
| cekim-plani.md | Her çekimin metni ve dayandığı URL'ler |
| model.obj | İlk çekimin montaj görünümü. Özel renk adları Sahne için saklanır. |
| katalog.txt | Bölümün kullandığı katalog parçaları, adetleri ve özetleri |
| proje.sahne | [Sahne Studio](https://tahircivann.github.io/sahne-studio/) içinde **Proje → Dosyadan aç**. Ses, nesneler ve metinler düzenlenebilir. |
| studio.yaml | Studio'nun **YAML → Dosya aç** alanında kullanılan sadeleştirilmiş, ses verisi içermeyen sürüm. 4,5 milyon karakter sınırı aşılırsa atlanır. |

Studio aktarımı her sahnenin montaj durumunu ve yaklaşık kamera dönüşünü saklar. Özel hareketler, etiket okları, ara kadrajlar ve grafik düzeni Python aracında üretilir. Tam tekrar için `bolum.yaml` ve `parcalar.yaml` dosyalarını koru. Bu iki dosyayı Studio'nun YAML kutusuna yükleme.

Her yeni bölümden sonra şu beş soruya birer cümle yaz.

1. İzleyicinin en çok zorlandığı yer neresiydi?
2. Hangi kaynak veya ölçüm kararımızı değiştirdi?
3. Hangi 3D parça bir sonraki derste tekrar kullanılabilir?
4. Hangi sahne veya ses yeniden kaydedilmeli?
5. Hangi iddiayı gerçek cihazda henüz doğrulamadık?
