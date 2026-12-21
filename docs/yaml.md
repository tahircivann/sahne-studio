# YAML ile senaryo ve 3D model

Üst çubukta **YAML** düğmesini aç. Hazır deniz feneri örneğinde `scale` değerini 2 yap. **Önizle** ile ölçülerin ikiye katlandığını kontrol et. Kamera nesneyi otomatik kadraja alır. Görsel büyüklük için `yakin` değerini değiştir.

| Dosya | Denenecek özellik |
| --- | --- |
| [Başlangıç](../web/studio.yaml) | Kaynak notlarından üç sahne ve aynı nesneyi kullanan çekimler |
| [Deniz feneri](../examples/deniz-feneri.yaml) | 14 parçalı düzenlenmiş örnek, dikey montaj ve kamera anahtar kareleri |
| [Sehpa](../examples/sehpa.yaml) | Serbest yerleşim, dikey video, yalnızca tablanın hareketi |
| [Kodlama](../examples/kodlama.yaml) | 3D kullanmadan kod, çıktı ve anlatım |

## Yerel üretim

1. [Ollama](https://ollama.com/download) kur. İlk indirme için terminalde `ollama pull qwen3:4b-instruct` çalıştır. Uygulama açık değilse `ollama serve` ile başlat. `ollama list` ile model adını kontrol et.
2. ZIP paketini çıkar. Windows'ta `Baslat.bat`, macOS ve Linux'ta `sh Baslat.command` ile [stüdyoyu aç](http://127.0.0.1:8765). Yerel stüdyo `studio.local.yaml` dosyanı, yoksa `web/studio.yaml` örneğini okur. **Dosya aç** ile farklı bir YAML seçebilirsin.
3. `script.topic` ve `script.notes` alanlarını yaz. **Senaryo üret** sahne listesini ve proje başlığını yeniler. Üretilen metni bilgi, dil ve süre açısından denetle. Kaynak adresini açıp doğrula. Notlar otomatik doğrulanmaz.
4. `models` altında bir ad seç. `prompt` alanında nesneyi ve parçaların nasıl yerleşeceğini tarif et. **3D üret** seçilen kaydın `parts` listesini oluşturur. Model tek başına da kullanılabilir. `scenes` yoksa her model için bir sahne açılır.
5. Metni ve ölçüleri düzelt. **Önizle** ile sahne seç, zaman çubuğunu kaydır. Olası çakışma uyarısı parçaların eksenlere paralel sınır kutularına bakar. Dönmüş veya iç içe geçmesi gereken parçalarda da uyarı çıkabilir. Gerçek montajı ve güvenliği ayrıca kontrol et.
6. **Sahneyi ekle** seçili sahneden sonra tek sahne ekler. **Projeye uygula** onayla tüm projeyi değiştirir. Geçersiz model yanıtında açık proje korunur. **Geri al** son dosya veya üretim değişimini geri getirir. **YAML indir** ile yeni sürümü kaydet. Otomatik proje kaydı YAML düzenleme alanını saklamaz.
7. **JSON indir** düzenlenebilir proje verisini, **OBJ indir** seçilen geometriyi verir. JSON ve `.sahne` dosyalarında geometri gömülüdür. Kaynak istemleri, düzenlenebilir parçalar ve ayarlar için YAML dosyanı da sakla. **Açık projeden al** mevcut projeyi gömülü medya ve OBJ verileriyle kopyalar. Bir OBJ dosyasından ilk parça tariflerini geri çıkarmaz.

Canlı site ve tek HTML sürümü YAML düzenler, geometri oluşturur ve önizler. Ollama düğmeleri ve MP4 dışa aktarımı yerel sunucuda çalışır. CPU ile bir üretim birkaç dakika sürebilir. Zaman aşımında `timeout` değerini artır. Model kurulu değilken `scenes` ve `parts` elle düzenlenebilir.

## Alanlar

`version: 1` zorunludur. Kullanmadığın bölümleri çıkarabilirsin. Girinti için boşluk kullan. Renkleri ve sayıya benzeyen metinleri tırnak içine al. Kod çalıştıran YAML etiketleri, bağlantılar ve dışarıdan dosya yükleme desteklenmez.

| Bölüm | Kontroller |
| --- | --- |
| `ollama` | `model`, `temperature` 0–2, `seed`, `context` 1024–16384, `max_tokens` 64–8192, `timeout` 5–900 saniye, isteğe bağlı `threads` 1–64. Model adı verilmezse önce SAHNE_MODEL, ardından qwen3:4b-instruct kullanılır. |
| `project` | `title`, `brand`, `color` deniz/gunes/mor, `ratio` land/tall, `music` none/tema/custom, gömülü `custom` ses, `volume` 0–100, `captions`, `progress`, `fade`, `duck` |
| `render` | `resolution` 720/1080/2160, `fps` 30/60. Tek dosya ve canlı sürümde en fazla 1080p ve 30 fps hedeflenir. |
| `script` | `topic`, `notes`, `language`, `system`, `count` 1–24, `seconds` 1–60, `types` listesi. Senaryo türleri type, globe, date, quote, code, ring, compare, physics. |
| `script.model` | Üretilen sahnelerin tümüne aynı modeli koyar. Sadece metin veya kod için bu alanı çıkar. `script.overrides` listesi sahne sırasına göre kamera, model, etiket ve diğer alanları üretimden sonra uygular. |
| `defaults` | Sahnelerin ortak ayarları. Sahneye yazılan değerler önceliklidir. |
| `scenes` | `baslik`, `metin`, `speech`, `etiket`, `kaynak`, `sure`, `tip` veya `model`. Elle ayrıca image, polka ve model şablonları kullanılabilir. Kod için `code` ve `result`, grafik için `deger` ve `ikinci`. |
| Ses | `lang` tr/pl, `enhance`, `volumeV` 0–180, `inV`, `outV`, `delay` saniye. `speech` anlatım metnidir. Ses sekmesinden kayıt ekle veya metni seslendir. |
| `models.<ad>` | `prompt`, `system`, `shapes` box/cylinder/cone/sphere, `max_parts` 1–64, `segments` 6–64, `unit` m/cm/mm/unit, `scale`, `palette`, `parts` |
| Yerleşim | `layout` free/stack-x/stack-y/stack-z. Sıralamada seçilen eksen boyunca parça sınırları kullanılır ve o eksendeki konum yeniden hesaplanır. `gap` ek boşluktur. `round: true` silindir ve koni derinliğini genişliğe eşitler. |
| Parçalar | `name`, `shape`, `size: [genişlik, yükseklik, derinlik]`, `at: [x, y, z]` merkezdir. +Y yukarı. `rotation` dereceyle sırayla X, Y, Z. `color` verilirse paletin önüne geçer. `unit` ölçü etiketidir. OBJ koordinatlarını dönüştürmek için `scale` kullan. |
| Kamera | `aci`, `egim`, `donus`, `yakin`, `hareket` turn/still/explode/assemble, `ayrim`, `parca` sıfırdan başlayan sıra numarası, `eksen` all/auto/up/down/left/right/front/back, `rehber`, `section`, `plane`. Anahtar karelerde `keys` altında `at` 0–1, `x`, `y`, `yaw`, `zoom` ve sahne düzeyinde `linear`. |

Ölçekli OBJ en fazla 45.000 üçgen, 64 parça ve 3 MB olabilir. OBJ renkleri Sahne'nin okuduğu `usemtl sahne_rrggbb` satırlarında taşınır. Diğer yazılımlarda renkleri yeniden ataman gerekebilir. WebGL 2 yoksa OBJ için işlemciyle çizim yapılır. Kesit ve yerleşik cıvata WebGL 2 gerektirir. Proje sınırı 80 sahne ve 10 dakikadır.

## Komut satırı

İsteğe bağlı otomasyon için Node.js 20+ kullan. Hazır YAML dosyasını derlemek için paket yüklemek gerekmez. Model üretiminde ayrıca Python 3.10+ ve Ollama gerekir. Python yolu için SAHNE_PYTHON ayarlanabilir.

```sh
node tools/pipeline.cjs web/studio.yaml --check
node tools/pipeline.cjs examples/deniz-feneri.yaml --out output/fener
node tools/pipeline.cjs examples/kodlama.yaml --generate script --out output/python
node tools/pipeline.cjs examples/sehpa.yaml --generate model --id sehpa --out output/masa
node tools/pipeline.cjs web/studio.yaml --generate all --out output/bolum-01
```

Her komuta yeni bir çıktı klasörü ver. `--check` düzenlenebilir sahnelerin ve mevcut geometrinin derlenmesini sınar. `--generate all` önce istemi bulunan modelleri, sonra senaryoyu üretir. Sonuçta `studio.yaml`, JSON biçiminde `proje.sahne` ve model başına bir OBJ oluşur. Projeyi stüdyoda açıp onayladıktan sonra videoyu dışa aktar.

## Gizlilik ve doğrulama

Yerel sunucu Ollama'ya 127.0.0.1 üzerinden bağlanır. Yerel ağırlık kullan, bulut modellerini kapatmak için Ollama'yı OLLAMA_NO_CLOUD=1 ile başlat. Sahne örnekleri kişisel notlarını kullanmaz. İstemler, notlar, gömülü medya ve sesler YAML veya proje dosyasında bulunabilir. Bunları paylaşmadan önce kontrol et. `*.local.yaml`, `*.local.yml` ve `output/` Git dışında kalır.

Qwen3 4B Instruct ile deniz feneri için üç sahne ve dört parçalı geometri, kodlama için bir sahne ve sehpa için beş kutu üretildi. İlk sehpa çıktısında tabla ile dört ayağın sınırları çakıştı. Örnek dosyada merkezler düzeltildi. Fenerin düzenlenmiş örneği 14 parça, 2560 üçgen ve 18 saniyedir. Bu ölçüler aynı istemin her bilgisayarda birebir aynı sonucu vereceği anlamına gelmez.

`python3 -m unittest discover -s tests` ve `node tests/recipe.cjs` ile doğrula. İsteğe bağlı `node tests/workshop.cjs` arayüz testi jsdom 26 gerektirir. [js-yaml 4.1.1](https://github.com/nodeca/js-yaml) [MIT lisansı](../web/jsyaml.LICENSE.txt) ile pakete dahildir.
