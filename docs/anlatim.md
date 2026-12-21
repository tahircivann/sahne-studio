# Tek sahneye anlatım önerisi al

Dron videosunun girişini kısaltmak için bölümün geri kalanını tekrar yazdırmaya gerek yok. Araç, seçtiğin sahne için bir öneri üretir. Özgün dosyalar yerinde kalır. Yeni klasörde karşılaştırma metni, ölçüm raporu ve izleyebileceğin sessiz bir taslak bulursun.

## 1. Sahneyi ve hedefi seç

[ESP32 örneği](../examples/esp32/anlatim.yaml) ile [sehpa örneği](../examples/ders-sablonu/anlatim.yaml) aynı komutları kullanır. Kendi bölümünde `bolum.yaml` yanına `anlatim.yaml` ekle. `shot` alanına çekimin `id` değerini yaz.

```yaml
shot: giris
instruction: Açılış sorusunu kısa tut. İkinci cümlede olası nedeni günlük dille açıkla.
ollama:
  model: qwen3:4b-instruct
  temperature: 0.1
  seed: 42
  max_tokens: 192
  context: 4096
  timeout: 300
```

`max_tokens` üretilen yanıtın üst sınırıdır. Giriş metninin tokenları ayrı sayılır. `timeout` saniye cinsindendir. Tüm model alanları için [yerel ayarlara](yaml.md) bak. Kişisel talimatları Git dışında kalan `anlatim.local.yaml` içinde saklamak için komutlara `--config examples/esp32/anlatim.local.yaml` ekle.

## 2. Önizle

Kaynak kod deposunun kök dizininde Python 3.11 veya 3.12 kullan. Ders paketleri kuruluysa ilk komutu atla.

```sh
python -m pip install -r tools/lesson/requirements.txt
python -m tools.lesson.review examples/esp32/bolum.yaml
```

Çıktı klasörü belirtmediğinde araç yalnızca yerel önizlemeyi gösterir. Model çalışmaz. İstekte talimatın, seçili sahnenin başlığı, bilgi satırları ve ekranda görünen cümleleri bulunur. Kaynak URL listesi, diğer sahneler, kamera ayarları, 3D geometri, ses dosyaları ve okunuş alanları eklenmez. Metin alanlarına özel bilgi yazma.

Cümle numaraları `c1`, `c2` biçimindedir. İki alanlı bir cümle için özel okunuş zaten tanımlanmıştır. Ekrandaki metin bağlam olarak gösterilir ve iki alan da değişmeden korunur. Tüm cümleleri bu şekilde kilitli olan bir sahne modele gönderilmez.

## 3. Öneriyi karşılaştır

[Ollama](https://ollama.com/download) uygulamasını aynı bilgisayarda çalıştır. İlk model indirmesi için internet gerekir. Yalnızca yerel ağırlık kullan. Bulut özelliklerini kapatmak için Ollama'yı `OLLAMA_NO_CLOUD=1` ortam değişkeniyle başlat.

```sh
ollama pull qwen3:4b-instruct
python -m tools.lesson.review examples/esp32/bolum.yaml --out output/dron-oneri
python -m tools.lesson output/dron-oneri/bolum.yaml --check
```

| Çıktı | Kullanım |
| --- | --- |
| `karsilastirma.txt` | İlk metni ve öneriyi satır satır karşılaştır. İnceleme uyarılarını buradan oku. |
| `olcum.json` | Yeni model çağrısı, giriş ve çıkış tokenları, önbellek durumu ve öneri almak için geçen saniyeler. |
| `bolum.yaml` ve `parcalar.yaml` | Yeni metinleri içeren, ses profili çıkarılmış sessiz çalışma kopyası. |

Her denemede yeni bir `--out` klasörü seç. Hatalı yapı, beklenmeyen satır, eksik cümle sonu ve kesilen yanıt taslağa yazılmaz. Biçim denetimi modelin teknik bir bilgiyi doğru aktardığını garanti etmez. Özellikle yön, sayı, ürün sürümü ve güvenlik ifadelerini [kaynak notlarınla](../examples/esp32/NOTLAR.md) karşılaştır.

Araç rakamlarda, soru biçiminde, bazı yön sözcüklerinde değişiklik veya olasılık ifadesinde kayıp saptarsa öneriyi karşılaştırmada gösterir ve taslakta eski cümleyi bırakır. Örneğin “itki üretemeyebilir” ifadesi “itki üretmez” olursa inceleme uyarısı çıkar. Bu basit dil kontrolleri bütün anlam değişikliklerini yakalayamaz.

İstersen taslak üzerinde düzenleme yapıp [3D önizleme](3d-ders.md) al. Onayladığın satırları asıl bölümün `captions` listesine geçir. Sonrasında kayıtlarını veya [yerel ses profilini](voicebox.md) kullan. Bu komut ses sentezi, video çizimi veya yayın başlatmaz.

## 4. Aynı çalışmayı tekrar kullan

```sh
python -m tools.lesson.review examples/esp32/bolum.yaml --out output/dron-tekrar
```

Aynı istekle ikinci çalıştırmada yeni model çağrısı yapılmaz. İlgisiz bir sahnenin değiştirilmesi kayıtlı öneriyi geçersiz kılmaz. Araç o sahnenin güncel halini yeni kopyaya alır. Seçili metin, talimat veya model ayarları değişirse yeni öneri üretilir. Aynı model adıyla farklı ağırlıklar kurduysan `--refresh` ekleyerek öneriyi yenile.

Öneriler yerel `output/.lesson-review/` dizininde saklanır. Metinler kişisel olabilir. Çalışma kopyası bölümün kaynaklarını ve notlarını taşır. Paylaşmadan önce içeriği kontrol et.

Ölçümler yalnızca bu öneri çağrısına aittir. `input_tokens` ve `output_tokens` Ollama sayaçlarından gelir. Eksik değerler `null`, kayıtlı öneri kullanıldığında yeni tüketim `0` olur. `seconds` model bekleme süresini veya yerel öneriyi okuma süresini ölçer. Video çizimi ve ses sentezi bu ölçüme dahil değildir.
