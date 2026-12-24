# Yayın sonrası yapılacaklar

Güncel durumu [GitHub Issues](https://github.com/tahircivann/sahne-studio/issues) üzerinden takip et.

## 3D nasıl yapılır videoları

[Üretim iş listesi #31](https://github.com/tahircivann/sahne-studio/issues/31) · [ESP32 pilotu](../examples/esp32/NOTLAR.md) · [Kılavuz](3d-ders.md)

İlk hedef aynı düzenleme için daha az metin göndermek ve onaylanan çalışmayı tekrar kullanmak. İlk üretim, değişikliksiz tekrar, tek cümle ve tek kamera değişikliği ayrı ölçülür. Video süresi ile üretim için geçen süre ayrı tutulur.

| Sıra | Görev | Önce gerekenler |
| --- | --- | --- |
| Tamamlandı | [#20](https://github.com/tahircivann/sahne-studio/issues/20) Yalnızca seçilen sahnenin anlatımına öneri al. Giriş ve çıkış tokenlarını ölç. | — |
| Tamamlandı | [#21](https://github.com/tahircivann/sahne-studio/issues/21) Kısa YAML formuyla yeni bir bölüm klasörü oluştur. | — |
| Tamamlandı | [#23](https://github.com/tahircivann/sahne-studio/issues/23) Ortak 3D parça, kamera ve hareket kataloğu oluştur. [Kılavuz](katalog.md) | — |
| P1 | [#22](https://github.com/tahircivann/sahne-studio/issues/22) Ürün, sürüm ve kaynak çelişkilerini incele. | #21 |
| P1 | [#24](https://github.com/tahircivann/sahne-studio/issues/24) Onaylı bilgilerden çekim planı öner. Değişen sahneleri editöre göster. | #20–23 |
| P1 | [#25](https://github.com/tahircivann/sahne-studio/issues/25) Görünürlük, montaj sırası, yön ve güvenli durumları denetle. | #22 |
| P1 | [#26](https://github.com/tahircivann/sahne-studio/issues/26) Telaffuz sözlüğü ve hedef süreyle ses provası yap. | — |
| P1 | [#27](https://github.com/tahircivann/sahne-studio/issues/27) Sadece değişen sahneyi çiz ve kesilen işi sürdür. | #26 |
| P2 | [#28](https://github.com/tahircivann/sahne-studio/issues/28) Hareketleri ve yön oklarını Studio’ya aktar. | #11 ile birlikte |
| P2 | [#29](https://github.com/tahircivann/sahne-studio/issues/29) Yapım kılavuzu, fiziksel çekim listesi ve yayın kontrollerini üret. | #22, #25, #26 |
| P2 | [#30](https://github.com/tahircivann/sahne-studio/issues/30) İki dersin ilk üretim ve revizyon maliyetlerini karşılaştır. | #20, #26, #27 |

[İlk çalışan özellik](anlatim.md) tek sahneyi inceler, cümleleri karşılaştırır ve metin değişmediyse son öneriyi tekrar kullanır.

## Kodlama mülakatı videoları

[Kılavuz](kodlama.md) · [Number of Islands örneği](../examples/kodlama/ada-sayisi/bolum.yaml)

| Sıra | Görev | Önce gerekenler |
| --- | --- | --- |
| Tamamlandı | `kind: kod` bölümleri: grid gezinmesi, vurgulu kod, kartlar ve uç durumlar. İlk soru Number of Islands. | — |
| P1 | Soru, neden kritik, fikir ve uç durumlardan oluşan kısa formdan taslak bölüm üret. | — |
| P1 | Dizi, iki işaretçi, ağaç ve dinamik programlama soruları için animasyonlu görünümler ekle. | Sıradaki soru |
| P2 | Sayaç ve durum etiketlerini YAML'dan seç. Şimdilik ada sayısına göre yazılı. | Sıradaki soru |

## Doğrulama

- [x] [ESP32 pilotu](../examples/esp32/NOTLAR.md) ve sehpa şablonuyla çevrimdışı 3D üretim, WAV zamanlama ve Studio aktarımını dene.
- [ ] Fiziksel kitte yön, güç, lehim ve sensör sonuçlarını doğrula. Gerçek kayıtla prova sesini değiştir.
- [ ] #28 Studio'ya hareketli grupları ve işaret oklarını doğrudan aktar. Mevcut aktarım her sahnenin sabit montaj durumunu içerir.

- [ ] Fiziksel mikrofon, izin reddi, duraklatma, video klibinde ileri ve geri sarma, WebM indirme ve mobil görünümü gerçek tarayıcıda kontrol et.
- [x] #1 Qwen3 4B Instruct ile konu ve notlardan düzenlenebilir senaryo üret. Eksik model ve bozuk JSON durumlarını doğrula.
- [x] #8 Metinden 3D üret, geometriyi ve ölçeği önizle, onayla ve yeniden aç. [Örnekler](yaml.md)
- [ ] YAML atölyesinin mobil yerleşimini ve gerçek tarayıcı indirmelerini kontrol et.
- [ ] #11 ve #14 WebGL destekli cihazda anahtar kareleri ve cıvata kesitini önizleme ve çıktı arasında karşılaştır.
- [ ] #19 Aynı projenin Türkçe ve Lehçe seslerini değiştirip yeniden aç. İki MP4 ve iki SRT dosyasını karşılaştır.
- [ ] Lehçe telaffuzu ve çocuklara yönelik metni ana dili Lehçe olan bir editörle kontrol et.

## Sonraki geliştirme sırası

1. #10 Çok katmanlı zaman çizelgesi ve bağımsız video kırpma.
2. #12 Malzeme, metaliklik, pürüzlülük ve normal haritası.
3. #17 Onaylı YouTube yüklemesi, özel görünürlük ve iptal testi.
4. #18 Konu ve kanal karşılaştırması, dönemsel eğilimler.

## Bu sürümde eklenenler

- #3 Statik GLB, glTF ve STL içe aktarma, Blender ile FBX dönüştürme ve dört örnek.
- #6 Vikipedi, Crossref, elle kaynak ekleme ve aynı birimde sayısal fark uyarıları. Anlam ve bağlam editör tarafından incelenir.
- #7 Wikimedia Commons fotoğraf ve video araması, önizleme, lisans ve eser sahibi kaydı.
- #9 Onaylı medyayla üretim, yerel taslak ve tamamlanan seslerin yeniden kullanılması. Render kesilirse proje yeniden dışa aktarılır.
