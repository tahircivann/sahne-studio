# İlk bölümün yapım notları

**ESP32 ile mini dron nasıl yapılır?** Konu, Espressif ESP32-S2-Drone V1.2 eğitim kitinin montaj mantığı ve uçuş öncesi kontrolleri. Başlangıç sorusu, dört motor çalışırken bile kalkışta neden dengesizlik olabileceği. İzleyicinin bölüm sonunda çözmesi gereken iş, ön yönünü bulup A ve B pervanelerini doğru millerle eşleştirmek.

## Kurgu

| Süre | Görüntü | İzleyicinin kontrolü |
| --- | --- | --- |
| 00:00–00:28 | Bitmiş dron döner, kamera karta yaklaşır. | Kitin tam sürümü nedir? |
| 00:28–00:41 | Parçalar katmanlara ayrılır. | Motorlar, iki tip pervane ve tek hücreli pil doğru mu? |
| 00:41–01:21 | Ayak, halka, motor ve kartın altı yakından görünür. | Dört ayak zemine oturuyor mu? Kablo, mil ve lehim doğru mu? |
| 01:21–01:50 | Hedef kart, motor ayarı ve yükleme komutları görünür. | Kart ve yazılım eşleşti mi? Pervaneler sökük mü? |
| 01:50–02:24 | Pil konumu, güç ve masa kontrolü gösterilir. | Gerilim, soket kutupları ve sensör durumu doğrulandı mı? |
| 02:24–02:43 | Yukarıdan dört motor, iki renk ve dönüş okları görünür. | Anten arkadayken sol ön hangi tip? |
| 02:43–03:09 | Korumalar takılır, izleyiciye soru sorulur. | Enerji kesikken sürtme var mı? Çapraz eşleşme doğru mu? |

## Fiziksel çekim için masa listesi

- ESP32-S2-Drone V1.2 kartı, uygun dört ayak, 4 lastik yuva, kartla uyumlu yön çiftlerinden 4 adet 720 fırçalı motor.
- 46 mm pervane seti, 2 A ve 2 B, uyumlu korumalar. Mil ve göbek çapını ayrıca doğrula.
- 1S 300 mAh LiPo, uyumlu 1S şarj cihazı, pil sabitleme aparatı. Şişmiş, yırtık veya ısınan pili kullanma. Şarjı gözetimsiz bırakma.
- Veri aktarabilen USB kablosu, multimetre, gözlük, havalandırma, lehim ekipmanı ve yeterli deneyim. Enerjiyi kesmeden lehim veya mekanik ayar yapma.
- Bilgisayar, ESP-IDF 5.5 ortamı ve uyumlu ESP-Drone istemcisi. Satın almadan önce kart revizyonu ve uygulama desteğini kontrol et.

### Yön kartı

Üstten bak. Anten sana yakın, burun karşıda olmalı. Renk yalnızca görsel açıklamadır. Tipi ve motor yönünü gerçek kitin belgesinden kontrol et.

| Konum | Sol | Sağ |
| --- | --- | --- |
| Ön | M4 · A · saat yönü | M1 · B · saat yönünün tersi |
| Arka | M3 · B · saat yönünün tersi | M2 · A · saat yönü |

### Yazılım provası

[ESP-IDF kurulumunu](https://docs.espressif.com/projects/esp-idf/en/release-v5.5/esp32s2/get-started/index.html) tamamladıktan sonra yeni çalışma dizininde bu bölümün referans aldığı kaynak sürümünü seç. Bu komutlar eğitim kılavuzudur. Dron yazılımını bu çalışmada derlemedik veya fiziksel karta yüklemedik.

```sh
git clone https://github.com/espressif/esp-drone.git
cd esp-drone
git checkout 9d5a4f85199ea056f40472b2248e10dcb6988b5c
idf.py set-target esp32s2
idf.py menuconfig
```

ESPDrone Config altında V1.2 kartı ve **brushed 720 motor** seçimini denetle. Başlangıç motor testini kapalı tut. Varsayılan ağ parolasını herkese açık çekimde gösterme. Ayarları kaydet ve derle.

```sh
idf.py build
```

Pili ve tüm pervaneleri ayır. USB veri kablosunu tak. PORT yerine fiziksel kartın seri portunu yaz. Yükleme kartın yazılımını değiştirir. Doğru cihazı seçtiğinden emin ol.

```sh
idf.py -p PORT flash monitor
```

USB bağlantısını ayır. Pervaneler sökükken düz ve sabit zeminde, gaz sıfırda, motorlar kilitliyken bağlantı ve sensör kontrollerini yap. Bu sürümün olağan açılışında motorların dönmemesi beklenir. Yazılımdaki bakım testinin ayrı bir ayarı vardır. Motor kimliği ve yönü doğrulanmadan pervaneleri takma. Üreticinin pervanesiz test yöntemini ve gerçek motor tipini kontrol et. Pili ayırdıktan sonra pervaneleri eşleştir.

## Bu provadan çıkan kararlar

1. **Sürüm kaydı şart.** [Parça tablosunda](https://docs.espressif.com/projects/espressif-esp-drone/en/latest/hardware.html) 716 ve alternatif 720 var. [Sabitlenen yazılımda](https://github.com/espressif/esp-drone/blob/9d5a4f85199ea056f40472b2248e10dcb6988b5c/main/Kconfig.projbuild) bu kart için 720 seçili. Başka bir kartta seçimi yeniden doğrula.
2. **Yön bilgisini perspektife bırakma.** Karar adımında kamerayı 90 dereceye sabitledik. Ön işaretini, A/B harflerini, motor numaralarını ve okları [üreticinin çizimiyle](https://docs.espressif.com/projects/espressif-esp-drone/en/latest/_images/espdrone_s2_v1_2_diretion2.png) karşılaştırdık. Bir sonraki çekimde karttaki gerçek baskıyı makro göster.
3. **Bir kez çiz, çoğalt.** Bir kol tanımını dört açıyla çağırdık. Kablo, halka, koruma, pil ve motor için ayrı görünürlük grupları var. Pervanesiz kontrol sahnesinde pervaneyi gizledik. Pil bağlantısının takılı ve ayrılmış durumlarını ayrı gruplar yaptık.
4. **Sesi önce zamanla.** İlk prova yaklaşık 3:36 sürdü. eSpeak hızını 157'den 179'a çıkarıp altyazı için asgari okuma süresini koruduk. Son süre 3:09. 41 cümlenin kayıt listesi hazır. Prova sesi mekanik. Kanal sürümünde kendi sesini kullan, özellikle kart adını ve seri portu yeniden oku.
5. **Doğrulamayı ayır.** 13 sahneyi, 4.543 kareyi, videonun ses süresini, proje aktarımını ve yön eşleşmelerini yazılımla kontrol ettik. Tasarım, üretim ölçüleri, elektrik şeması veya aerodinamik simülasyon sağlamaz. Ağırlık, itki, akım, sensör kalibrasyonu, lehim, bağlantı ve uçuş gerçek kartta sınanmadı.

## Sonraki gerçek çekimde ekle

- Kartın iki yüzünü, sürüm baskısını ve yuvanın mekanik oturuşunu çek. Altta hangi iki pedin hangi motora gittiğini makro göster.
- Gerçek ortamda derleme kaydını, kartın açılış günlüğünü ve pervanesiz sensör testini kaydet. Seri numaralarını, ağ adını ve özel bilgileri gizle.
- Bağlantı veya motor yönü belirsizse testi durdur. Kartın [sürümle eşleşen kontrol listesini](https://github.com/espressif/esp-drone/blob/9d5a4f85199ea056f40472b2248e10dcb6988b5c/docs/en/rst/gettingstarted.rst) uygula. Fiziksel test sonuçlarını görüntülemeden uçuş başarısı iddiasında bulunma.
- [Tekrar kullanılacak üretim standardı](../../docs/3d-ders.md) ile sonraki bölümü aç.
