# Parça kataloğu ve hazır çekimler

Yeni bir montaj videosu için koordinatları ve kamera sayılarını baştan yazman gerekmez. Ortak parçalar [`katalog/`](../katalog) klasöründen gelir. Kameralar, montaj hareketleri ve etiket konumları adlarıyla seçilir. Bir bölüm, adım listesi olan kısa bir formdan başlar.

3D görüntü yapay zekâ ile üretilmez. Araç YAML'daki kutu, silindir, halka, çubuk ve kanat şekillerini hesaplayıp OpenGL ile çizer. Aynı YAML her seferinde aynı videoyu verir ve ağ bağlantısı gerekmez. Yapay zekâ yalnızca isteğe bağlıdır. Ollama ile [tek sahnenin anlatımına öneri](anlatim.md) alınabilir. Editördeki **3D üret** basit taslak modeller çıkarır. Gerçek bir model gerekiyorsa GLB, glTF, STL veya OBJ içe aktarılır.

## Hızlı başlangıç

[Robot araba örneği](../examples/robot) iki dosyadan oluşur. `parcalar.yaml` parçaların yerini, `yeni.yaml` ise montaj adımlarını tanımlar.

```sh
python -m tools.lesson.start examples/robot/yeni.yaml
python -m tools.lesson episodes/robot-araba/bolum.yaml --check
python -m tools.lesson episodes/robot-araba/bolum.yaml --preview --out output/robot-plan
```

İlk komut `episodes/robot-araba/` klasörüne 11 sahnelik bir taslak yazar: açılış sorusu, her adım için bir çekim, güvenlik ve son kontrol. `--check` her hazır kameranın sayısal karşılığını da yazdırır. Bir kamerayı ince ayarlamak istersen bu sayıları `bolum.yaml` dosyasına kopyalayabilirsin. Önizlemede `plan.jpg` ve `kapak.jpg` dosyalarına bak.

Katalogdaki tüm parçaları ölçüleri ve işaret noktalarıyla görmek için:

```sh
python -m tools.lesson.katalog
```

## Adım formu

Form [`ders-sablonu/yeni.yaml`](../examples/ders-sablonu/yeni.yaml) ile aynı alanları kullanır. Tek fark `template` yerine `model` ve `steps` yazılmasıdır. `model` formla aynı klasördeki parça dosyasının adıdır.

```yaml
model: parcalar.yaml
headline: "İki tekerlekli\nrobot araba"   # isteğe bağlı açılış ve kapak başlığı
steps:
  - group: motor
    title: "Motorlar\naltta"
    lines: ["Miller dışarı bakmalı"]
    say: ["Motorları plakanın altına vidala."]
    move: {preset: yerine-otur, axis: -y}
    labels:
      - {target: sag-motor.mil, text: Mil}
```

| Alan | Anlamı |
| --- | --- |
| `group` | Bu adımda eklenen grup ya da en fazla altı grubun listesi. Önceki adımların grupları görünür kalır. |
| `title`, `lines`, `section` | En fazla iki satırlı başlık, 1–5 madde ve bölüm etiketi. `lines` yoksa ürün adı yazılır. |
| `say` | Altyazı ve anlatım cümleleri. Özel okunuş için `[metin, okunuş]` yaz. |
| `camera` | Hazır kamera adı veya sözlüğü. Yazılmazsa araç seçer. |
| `move` | Varsayılan değer `yerine-otur`. Hareket istemiyorsan `yok` yaz. |
| `labels` | Etiketler. `at` yazılmazsa konum otomatik seçilir. |
| `hide` | Bu adımdan sonra görünmeyecek gruplar |

`camera` yazılmazsa ilk adım tüm modeli `genel` ile gösterir. Sonraki adımlar yeni grubu `yakin` ile çerçeveler. Yeni grup görünen bir grubun altında kalıyorsa, örneğin plakanın altındaki motorlar, `alttan-yakin` seçilir. `headline` yoksa başlık iki dengeli satıra bölünür.

## Katalog dosyası

Her dosya bir ürün ailesidir, örneğin `elektronik.yaml` veya `mobilya.yaml`. Dosyanın tek bir ölçü birimi vardır: `mm`, `cm` veya `m`.

```yaml
version: 1
unit: mm
palette:
  alu: "#b2cbdb"
parts:
  motor@1:
    title: Fırçalı mikro motor. Başlangıç gövdenin alt yüzü. Mil +Y yönünde.
    params:
      cap: {default: 7, min: 3, max: 20}
      boy: {default: 20, min: 5, max: 60}
    points:
      mil: [0, boy+4.9, 0]
    shapes:
      - {shape: cylinder, size: [cap, boy, cap], at: [0, boy/2, 0], color: alu}
```

- **Sürüm.** Her parçanın adı `ad@sürüm` biçimindedir ve kullanırken sürüm zorunludur: `use: elektronik/motor@1`. Yayımlanmış bir sürümü değiştirme. Değişiklik için `motor@2` ekle. Eski bölümler `@1` ile aynı şekilde çizilmeye devam eder.
- **Kilit.** [`katalog/kilit.txt`](../katalog/kilit.txt) her sürümün özetini tutar. Testler, yayımlanmış bir sürüm değişirse veya silinirse hata verir. Yeni sürümü `python -m tools.lesson.katalog --kilit` ile kilide ekle.
- **Başlangıç noktası.** Duran parçalarda alt yüzün ortası, dönen parçalarda dönme merkezidir. Parça `at` ile bu noktadan yerleşir. +Y yukarı, −Z öndür.
- **Parametreler.** `default` zorunludur. Sayılar için `min` ve `max`, seçenekler için `choices` yazılabilir. Renk gibi metin parametreleri yalnızca `default` alır ve şekillerde `$renk` olarak kullanılır.
- **İfadeler.** Sayı alanlarında parametrelerle `+ - * /` ve `min max abs sqrt sin cos` kullanılabilir. Açılar derecedir. Başka ad, nitelik veya komut kabul edilmez. Virgül içeren bir ifadeyi tırnak içine al: `"max(0.18, kalinlik/10)"`.
- **Noktalar.** `points` parçanın işaret noktalarıdır. Parça `anchor: sag-motor` ile kullanılınca `sag-motor.mil` gibi işaretler de oluşur. Etiketler ve kamera hedefleri bu adları kullanır.
- **Renkler.** Önce bölümün `palette` alanına, sonra katalog dosyasının paletine bakılır. Bölüm paletinde aynı adı vererek bir katalog rengini değiştirebilirsin.

## Parça dosyasında yerleşim

```yaml
unit: mm
library:
  sasi:
    - {use: elektronik/plaka@1, with: {en: 130, boy: 89}, at: [0, 0, 45.5]}
assembly:
  - {use: sasi, group: sasi, at: [0, 43.75, 0]}
  - {use: elektronik/dc-motor@1, group: motor, at: [38, 21.25, -27.5], anchor: sag-motor}
```

| Alan | Anlamı |
| --- | --- |
| `use` | `library` anahtarı veya `dosya/ad@sürüm` |
| `with` | Parçanın parametreleri. Sınır dışındaki değer hata verir. |
| `unit` | Modelin birimi. Farklı birimli katalog parçaları kendi ölçüsüne göre dönüştürülür. Birimler karışıksa `unit` zorunludur. |
| `count`, `step` | `count: 3, step: [10, 0, 0]` ortalanmış bir sıra, `count: [2, 1, 2]` bir ızgara üretir. En fazla 256 kopya yapılabilir. |
| `around`, `angle`, `spread` | Üst nesnenin Y ekseni çevresinde kopyalar. `around: 4` dört kopya üretir, `around: [45, -45, 135, -135]` açıları belirtir. |
| `on` | Öğeyi daha önce tanımlanan bir işaretin konumuna koyar. `at` bu noktaya eklenir. |
| `anchor` | İşaret adı. Kopyalarda adın sonuna 1, 2, 3 eklenir. |

`wire` şekli birden çok noktadan geçen kablodur: `{shape: wire, points: [[0, 0, 0], [10, 5, 0], [20, 5, 4]], diameter: 1.4, color: red}`. En az 2, en fazla 64 nokta alır.

## Hazır kameralar

Kamera bir ad (`camera: genel`) veya sözlük olabilir: `{preset: yakin, target: motor, from: [-10, 30], to: [20, 36], fill: 0.7}`.

| Ad | Görünüm |
| --- | --- |
| `genel` | Arka-yan çaprazdan tüm model, hafif dönüş |
| `tur` | Geniş yatay dönüş. Açılış için uygundur. |
| `ustten` | Tam üstten. Pervane yönü gibi düzen bilgileri için kullanılır. |
| `alttan` | Alttan geniş görünüm |
| `alttan-yakin` | Alttan yakın görünüm. Plakanın altındaki parçalar için uygundur. |
| `onden`, `yandan` | Önden (−Z) ve soldan (−X) |
| `yakin` | Hedefe yakın çapraz görünüm |

- `target` bir grup, grup listesi, işaret adı veya `[x, y, z]` noktası olabilir. Yazılmazsa görünen tüm gruplar çerçevelenir.
- `from` ve `to` `[yatay açı, yükseliş]` biçimindedir. Yatay açı 0 arkadan (+Z), 180 önden bakar. 90 derece yükseliş tam üstten bakar.
- `fill` hedefin kadrajı ne kadar dolduracağını belirler (0,2–0,98). `radius` işaret veya nokta hedefinin çevresinde bırakılan boşluktur.

Kadraj, hedefin çekim boyunca geçtiği tüm yerleri kapsar. Kamera hareket eden parçayı takip etmez, bu yüzden parçanın yerine oturuşu görünür.

## Montaj hareketleri ve açılım

```yaml
moves:
  motor: yerine-otur
  sol-teker: {preset: yerine-otur, axis: dis}
  pil: {preset: cikar, axis: y, distance: 30, interval: [0.4, 0.9]}
explode: {mode: dikey, base: sasi}
```

- `yerine-otur` parçayı uzaktan getirir ve çekimin %15–70 aralığında yerine oturtur. `cikar` parçayı %45–90 aralığında uzaklaştırır.
- `axis` `y`, `-y`, `x`, `-x`, `z`, `-z` veya `dis` olabilir. `dis` parçayı modelin ortasından dışarı doğru, baskın eksende hareket ettirir. Örneğin iki teker mile iki yandan gelir.
- `distance` yazılmazsa grubun o eksendeki boyunun 1,3 katı kullanılır. Bu değer modelin boyutunun %12'sinden küçük olmaz.
- `explode` sabit bir açılım görünümüdür. `dikey` grupları üst üste ayırır. Aynı yükseklikteki gruplar, örneğin dört pervane, birlikte hareket eder. `radyal` grupları yatayda dışarı iter. `base` yerinde kalan gruptur. Yazılmazsa en çok noktası olan grup seçilir. `gap` ve `amount` mesafeyi ayarlar. Elle yazılan `shifts` her zaman önceliklidir.

Sayılarla yazılmış `camera`, `moves: {grup: {from: [...], interval: [...]}}` ve `shifts` alanları eskisi gibi çalışır.

## Etiketler

`at` yazılmayan veya `at: auto` olan etiket hedefin yanına, modelin ve diğer etiketlerin üstüne gelmeyecek şekilde yerleşir. Bir etiketin ucu çekimin bir bölümünde kadraj dışında kalırsa `--check` ve üretim sırasında `Uyarı •` satırı yazılır.

## Görünüm ayarları

`bolum.yaml` içindeki `render` alanı:

```yaml
render:
  footer: 3D CANLANDIRMA     /     TEMSİLİ MODEL   # yazılmazsa dile göre seçilir
  background: ["#08111e", "#1c333c"]              # taban ve ışık rengi
  grid: true                                      # model alanındaki ızgara
  reveal: 0.55                                    # maddelerin arka arkaya çıkma süresi, 0 hepsi birden
```

Lehçe bölümlerde varsayılan alt yazı `ANIMACJA 3D / MODEL POGLĄDOWY` olur.

## Çıktıda katalog kaydı

Üretim, bölümün kullandığı her katalog parçasını adet ve özetiyle `katalog.txt` dosyasına yazar. Komut satırı aynı bilgiyi `Katalog • elektronik/motor@1 • 4× • 24b71095a1` biçiminde gösterir. Aynı özet, aynı parçanın aynı şekilde çizildiğini gösterir.

## Yeni parça ekleme

1. Parçayı uygun katalog dosyasına `ad@1` olarak ekle. `title` alanına başlangıç noktasını ve yönünü yaz.
2. Sık değişen ölçüleri `params` alanına sınırlarıyla koy. Etiket ve bağlantı noktalarını `points` alanına yaz.
3. `python -m tools.lesson.katalog` ile listeyi kontrol et, sonra bir bölümde `--check` ve `--preview` çalıştır.
4. Yayımlamadan önce `python -m tools.lesson.katalog --kilit` çalıştır.
