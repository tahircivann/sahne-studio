# Blender ile 3D film

`kind: sinema` bölümleri [Blender](https://www.blender.org/download/) ile çizilir. Haber, trend ve hikâye videoları içindir. Montaj dersleri için [3D ders](3d-ders.md), kod soruları için [kodlama](kodlama.md) kılavuzunu kullan. Çizim, seslendirme ve kurgu bilgisayarında yapılır. Kredi veya abonelik gerekmez.

Örnek: [`examples/yapay-zeka-2027`](../examples/yapay-zeka-2027)

```sh
python -m tools.lesson.sinema examples/yapay-zeka-2027/bolum.yaml --check
python -m tools.lesson.sinema examples/yapay-zeka-2027/bolum.yaml --voicebox "Profil adım" --out output/ad --voice-only
python -m tools.lesson.sinema examples/yapay-zeka-2027/bolum.yaml --out output/ad --resume
```

İkinci komut yalnızca sesi ve cümle zamanlarını hazırlar. Üçüncüsü filmi çizer. Çizilen kareler `output/ad/kareler` içinde kalır, bu yüzden yarıda kalan çizim `--resume` ile kaldığı yerden devam eder. Bir sahneyi değiştirdiğinde yalnızca o sahnenin kare klasörünü silip komutu yeniden çalıştır. Metni değiştirirsen zamanlar da değişir, yeni bir klasör seç.

| Dosya | İçerik |
| --- | --- |
| `bolum.yaml` | Anlatım, kaynaklar, sahne başlıkları ve kapak |
| `sahneler.py` | Her sahne için bir fonksiyon. Modeli kurar ve `update(saniye)` döndürür. |
| `yayin.yaml` | YouTube metinleri, bölümler ve Shorts |

- Sahne içindeki hareketler `s.cue(3)` ile üçüncü cümlenin başına bağlanır. Ses yeniden kaydedilirse kamera ve sayılar yeni süreye uyar.
- `pauses: [0, 0.8]` cümleden sonra ek sessizlik bırakır. Sıra `captions` ile aynıdır, birim saniyedir.
- Anlatımı Studio'da kendin kaydedeceksen `--voicebox` yazma. Film sessiz çizilir ve sahne süreleri `audio` içindeki `pace` ile, yani saniyede okuduğun karakter sayısıyla hesaplanır. Studio bir sahnede en fazla 380 karakter gösterir.
- Ortak parçalar (malzeme, ışık, kamera, 3D yazı, kare döngüsü) [`sinema_kit.py`](../tools/lesson/sinema_kit.py) dosyasındadır. `sahneler.py` Blender içinde çalışan koddur. Yalnızca güvendiğin dosyaları kullan.
- `source` satırı ekranın sağ üstünde görünür. Temsili bir görüntüyü ve sayının neyi ölçtüğünü burada yaz.
- `region` Shorts için kırpılacak alandır, varsayılanı kadrajın ortasıdır.
- `--draw-height 720 --samples 12` daha hızlı çizer ve görüntüyü 1080p'ye büyütür. `--workers` aynı anda çalışan Blender sayısıdır.
