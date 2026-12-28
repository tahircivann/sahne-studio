# Kodlama mülakatı videoları

`kind: kod` yazan bir `bolum.yaml` kodlama sorusu videosu üretir. Grid üzerindeki gezinme anlatımla aynı anda oynar. Çalışan kod satırı panelde vurgulanır. Kartlar ve uç durum örnekleri de aynı dosyadan çizilir. Seslendirme, altyazı, MP4, YouTube sayfası ve Studio filmi 3D derslerle aynı araçlardan gelir. Yapay zekâ veya ağ bağlantısı gerekmez.

[Number of Islands örneği](../examples/kodlama/ada-sayisi/bolum.yaml) 12 sahneden oluşur:
- Soru
- Komşuluk kuralı
- Mülakatçının neyi ölçtüğü
- Fikir
- BFS adım adım (iki sahne)
- Kodun tamamı
- Karmaşıklık
- Özyineleme sınırı
- Uç durumlar
- Girdiyi değiştirmek
- Özet

Grid gerekmeyen konular yalnızca kart ve kod sahneleriyle de anlatılabilir. [Yapay zekâyla kodlama örneği](../examples/kodlama/yapay-zeka/bolum.yaml) araştırma verilerini kartlarla, istem, test ve güvenlik örneklerini kod panelinde gösterir. Böyle bir bölümde `grids: {}` yaz. Kapakta ilk sahnenin kartları görünür. Alt yazıyı seriye göre `render.footer` ile değiştir.

```sh
python -m tools.lesson examples/kodlama/ada-sayisi/bolum.yaml --check
python -m tools.lesson examples/kodlama/ada-sayisi/bolum.yaml --preview --out output/ada-plan
python -m tools.lesson examples/kodlama/ada-sayisi/bolum.yaml --voicebox <profil> --out output/ada-sayisi
```

`--check` dosyayı denetler. Ayrıca animasyonlu her sahnede oynayacak olayları sırasıyla yazdırır. Önizleme `plan.jpg` ve `kapak.jpg` üretir. Son komut [Voicebox profilinle](voicebox.md) seslendirip videoyu yazar. Seslendirme için `--mode espeak` veya kendi kayıtların için `--mode takes` de kullanılabilir.

## Dosya yapısı

Üst alanlar 3D derslerle aynıdır: `title`, `brand`, `series`, `edition`, `subject`, `render`, `audio`, `sources`. Kodlama videosuna özel alanlar `grids`, `code`, `screens` ve `shots` alanlarıdır.

```yaml
grids:
  ornek: ["11000", "11000", "00100", "00011"]
  bos: []
code:
  bfs:
    file: num_islands.py
    marks: {scan: 12, found: 14-16, pop: 18, push: 24-25, done: 17, end: 26}
    text: |
      def num_islands(grid):
          ...
```

- `grids` 0 ve 1 dizilerinden oluşur. En fazla 12 satır ve 16 sütun olabilir. `[]` boş matristir.
- `code` için en fazla 40 satır ve satırda 80 karakter yaz. Girintide sekme değil boşluk kullan.
- `marks` gezinme olaylarını kod satırlarına bağlar. Animasyonda o an çalışan satır vurgulanır. Olaylar şunlardır:
  - `scan`: hücreye bakma
  - `found`: yeni ada
  - `pop`: kuyruktan veya yığından çıkarma
  - `push`: işaretleyip ekleme
  - `done`: ada sonu
  - `end`: cevap

  Satırlar `12`, `14-16` veya `"6, 14"` biçiminde yazılır.

## Sahneler

Her sahnede `id`, `section`, `title`, `lines`, `captions`, `refs` ve `view` bulunur. `view` neyin çizileceğini seçer:

| Görünüm | Ne çizer |
| --- | --- |
| `grid: ornek` | Grid |
| `grid` + `neighbors: [1, 1]` | Dört komşuya ok, çapraz köşelere çarpı |
| `grid` + `solved: true` | Çözülmüş grid ve ada numaraları |
| `grid` + `play: {algo: bfs, islands: [1, 1]}` | Adım adım gezinme. `islands: [2, son]` ikinci adadan sona kadar oynatır. `algo: dfs` yığınla çalışır |
| `code: bfs` | Kod paneli. `excerpt: 10-26` yalnızca o satırları gösterir |
| `cases` | 1–4 örnek: `grid`, `label`, `result` |
| `cards` | 1–3 kart: `label`, `value`, `note` |
| `screen: kesif` | Ekran kaydı veya ekran görüntüsü, adres çubuklu bir tarayıcı penceresinde. Liste yazılırsa her cümle kendi kaydını gösterir |

`grid` ve `code` birlikte yazılırsa ekran ikiye bölünür: kod solda, grid sağda. Bu düzende `lines` gerekmez.

- `beats` her altyazı cümlesinde kaç olay oynayacağını söyler. Toplamı sahnedeki olay sayısına eşit olmalıdır. Olayları ve sayılarını `--check` yazdırır. `beats` yazılmazsa olaylar bütün sahneye yayılır. Yeni ada ve kuyruk adımları, boş hücre taramasından daha uzun sürer.
- `focus` her cümle için vurgulanacak kod satırlarını seçer. Yalnızca animasyonsuz kod sahnelerinde kullanılır. Boş bırakılan `""` cümlede vurgu olmaz.
- `captions` içindeki ikinci metin okunuştur. Altyazıda `(1,0)` görünürken anlatımda "bir sıfır" okunur. İngilizce terimler Türkçe okunuşla yazılabilir, örneğin "be fe se".

## Ekran kayıtları

Bir oyunu, siteyi veya uygulamayı göstermek için kaydını `screens` altına ekle. Dosya yolu `bolum.yaml` dosyasına göredir. MP4, MOV, WebM, PNG ve JPG kullanılabilir.

```yaml
screens:
  kesif: {file: ekran/kesif.mp4, url: tahircivann.github.io/ada-avi}
  kod: {file: ekran/kod.mp4, url: tahircivann.github.io/ada-avi}
shots:
  - id: oyun
    view: {screen: [kesif, kesif, kod]}
```

- Liste her cümle için bir ad alır. Art arda aynı ad yazılırsa kayıt kesilmeden devam eder. Kayıt cümleden kısa kalırsa son karesinde bekler.
- `url` pencerenin adres çubuğunda görünür.
- Kayıt sağdaki sahne alanına sığdırılır. En net sonuç için yaklaşık 3:2 oranında, örneğin 1480 × 1008 kaydet.
- MP4 dosyaları git'e girmez. `--check` kayıtlar olmadan çalışır. Video üretilirken eksik kayıt hata verir.
- Ada Avı kayıtları `examples/kodlama/ada-sayisi/ekran-kaydi.mjs` ile alındı. Betik Chrome'u görünmez açar, oyunu oynatır ve her klibi `ekran/` klasörüne yazar: `node examples/kodlama/ada-sayisi/ekran-kaydi.mjs /tmp/profil examples/kodlama/ada-sayisi/ekran`. Tek bir klibi yenilemek için adını sona ekle, örneğin `pilot`.

## Yeni bir soru

1. `examples/kodlama/ada-sayisi` klasörünü kopyala.
2. `grids` ve `code` alanlarını değiştir.
3. `marks` satırlarını yeni koda göre düzelt.
4. Sahneleri ve cümleleri yaz.
5. `--check` çıktısındaki olay listesine bakıp `beats` sayılarını cümlelere dağıt.
6. `--preview` ile `plan.jpg` dosyasını kontrol et.
7. `yayin.yaml` içinde YouTube başlığını, açıklamasını, bölüm adlarını ve `shorts` listesini güncelle. Shorts alanları [3d-ders.md](3d-ders.md#shorts) içinde anlatılıyor.

Şimdilik animasyon 0/1 grid üzerinde BFS ve iterative DFS gezinmesini oynatır. Kod, kart ve örnek sahneleri her soru türünde kullanılabilir. Dizi, iki işaretçi, ağaç ve dinamik programlama soruları için animasyonlu görünümler sonraki adımda eklenecek.

Kod paneli macOS'ta Menlo, Linux'ta DejaVu Sans Mono kullanır. Başka bir yazı tipi için `SAHNE_MONO=/yol/font.ttf` ver veya dosyayı `web/mono.ttf` olarak koy.
