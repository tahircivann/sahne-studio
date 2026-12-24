# Dron videosunu kendi Voicebox profilinle seslendir

## İlk çalıştırma

1. ZIP dosyasının tamamını yazma iznin olan yerel bir klasöre çıkar. Arşivin içinden çalıştırma. [Python 3.12](https://www.python.org/downloads/) önerilir. Windows kurulumunda Python başlatıcısını etkinleştir. Debian ve Ubuntu'da gerekirse `python3-venv` paketini kur.
2. Aynı bilgisayarda [Voicebox](https://github.com/jamiepine/voicebox/releases) uygulamasını aç. Ses örneği bulunan kendi klon profilini kontrol et. Model yönetiminden Türkçe destekleyen **Chatterbox Multilingual** modelini indir. Uygulama açık kalsın.
3. `voicebox.local.yaml` dosyasındaki `profile` değeri Voicebox'taki adınla eşleşmeli. Dosya yoksa başlatıcı profil adını sorar. Aynı adla birden fazla profil varsa işlem durur.
4. Windows'ta **Seslendir.bat** dosyasına çift tıkla. macOS veya Linux'ta paketin klasöründe `sh Seslendir.command` komutunu çalıştır. Doğrudan `python3 Seslendir.py` de kullanılabilir. İlk açılışta Python paketleri internetten `.deps/voicebox-venv` içine kurulur. FFmpeg sistemde yoksa kurulumla gelen sürüm kullanılır.
5. İlk cümleyi dinle. Otomatik açılmazsa `output/.voicebox/prova.wav` dosyasını aç. Ses doğruysa terminale dön ve **Enter** tuşuna bas. **Q** yazıp Enter'a basarsan yalnızca prova kalır.
6. 41 cümlenin tamamı hazır olduğunda program sessiz aralıkları kısaltır, ses düzeylerini dengeler, müziği karıştırır ve görüntüyle altyazıları yeni sürelere uyarlar. Her çalıştırmada yeni bir `output/Dron-…` klasörü açılır. Cümleleri ve özellikle teknik terimleri videoyu paylaşmadan önce dinle.

## Dosyalar

| Dosya | Ne işe yarar? |
| --- | --- |
| `bolum.mp4` | İzlenecek video. Hazır görüntü yolunda 1080p, 24 kare/sn, H.264 ve AAC kullanılır. |
| `Studio-Ozel.html` | Bu kopyayı açıp **Şablonlar → ESP32 ile mini dron → Voicebox** etiketli kartı seç. Sesler içine gömülüdür. |
| `proje.sahne` | 13 sahneyi, modelleri ve anlatımı düzenleyebileceğin Studio projesi. |
| `film.sahne` | Sahneleri bitmiş filmin çekimlerinden oluşan Studio projesi. Yerel sunucuda **Film → Projede düzenle** ile açılır. |
| `anlatim.wav` | Müziksiz anlatım. |
| `altyazi.srt` | Cümle zamanları güncellenmiş Türkçe altyazı. MP4'te de yazı bulunur. |
| `okuma.txt`, `bolumler.txt` | Cümle zamanları ve bölüm başlangıçları. |

Studio, düzenleme için modelleri ve kamera hareketlerini sadeleştirir. Hazır videonun bütün çizimlerini ve işaretlerini yeniden üretmek için bölümün YAML dosyalarını sakla. Genel Studio'da **Şablonlar → ESP32 ile mini dron** kartı kişisel anlatım içermez. Özel kopyaya eklenen sesler sabittir. Metni değiştirirsen üretimi tekrar çalıştır.

## Yerel ayarlar

`Seslendir.py` proje kökündeki şu yapıyı okur. Örnek profil adını kendininkiyle değiştir.

```yaml
profile: "Profil adım"
port: 17493
timeout: 900
seed: 42
render: auto
```

- `auto` paketteki hazır 3D videonun zamanlamasını uyarlar. Kaynak kod deposunda hazır video bulunmadığı için modeli yeniden çizer. `fast` hazır video gerektirir. Görüntüyü, sahne düzenini veya ekrandaki yazıları değiştirdiğinde `full` seç. Tam çizim için OpenGL 3.3, Linux'ta EGL gerekir.
- `timeout` her cümle için saniye cinsinden bekleme süresidir. Bilgisayar yavaşsa 3600'e kadar artırabilirsin.
- Aynı profil, metin ve ayarlarla tekrar çalıştırınca tamamlanmış cümleler `output/.voicebox` klasöründen alınır. Prova da ilk cümle olarak kullanılır. Yeni bir okuma denemek için `seed` değerini değiştir.
- Seslendirme metnini `examples/esp32/bolum.yaml` içinde düzenle. İki metinli bir `captions` satırında ilk metin altyazı, ikincisi okunuştur. Tek metin ikisi için de kullanılır.

## Diğer dersler

[Kendi bölümünü oluşturmak](3d-ders.md) için bir şablonu `episodes/` altına kopyala. Kişisel YAML dosyasının ses bölümünü aşağıdaki gibi ayarla. Türkçe için `tr`, Lehçe için `pl` kullan.

```yaml
audio:
  mode: voicebox
  language: tr
  music: 0.095
  gap: 0.23
  voicebox:
    profile: "Profil adım"
    port: 17493
    timeout: 900
    seed: 42
```

```sh
python -m pip install -r tools/lesson/requirements.txt
python -m tools.lesson episodes/ilk/bolum.yaml --out output/ilk
```

Dosyayı değiştirmeden bir profili komut satırında seçmek için aşağıdaki komutu kullanabilirsin. Komut geçmişinde profil adı kalabilir. Bu yol doğrudan üretir. İlk cümle onayı ve özel HTML, dron başlatıcısına özgüdür.

```sh
python -m tools.lesson examples/esp32/bolum.yaml --voicebox "Profil adım" --out output/yeni-dron
```

## Gizlilik ve sorun giderme

- Sahne yalnızca `127.0.0.1` üzerindeki Voicebox API'siyle konuşur. Adresi uzaktan erişime açma. Bağlantı hatasında Voicebox çalışırken tarayıcıda `http://127.0.0.1:17493/docs` sayfasını kontrol et. Farklı port kullanıyorsan YAML'da `port` alanını düzenle.
- Profil, dil veya ses motoru eşleşmediğinde işlem durur. Model bulunamadığında Voicebox'ın model yönetiminde Chatterbox Multilingual indirmesini kontrol et. Üretim hatasının ayrıntıları için uygulamanın geçmişine bak.
- Sesler Voicebox geçmişinde ve yerel çıktı klasöründe saklanabilir. `voicebox.local.yaml`, özel HTML, WAV, proje ve önbellek dosyalarını herkese açık depoya veya paylaşımlı klasöre koyma. Üretim hiçbir dosyayı otomatik yayımlamaz.
