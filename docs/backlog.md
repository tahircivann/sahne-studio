# Yayın sonrası yapılacaklar

Güncel durumu [GitHub Issues](https://github.com/tahircivann/sahne-studio/issues) üzerinden takip et.

## Doğrulama

- [x] [ESP32 pilotu](../examples/esp32/NOTLAR.md) ve sehpa şablonuyla çevrimdışı 3D üretim, WAV zamanlama ve Studio aktarımını dene.
- [ ] Fiziksel kitte yön, güç, lehim ve sensör sonuçlarını doğrula. Gerçek kayıtla prova sesini değiştir.
- [ ] Studio'ya hareketli grupları ve işaret oklarını doğrudan aktar. Mevcut aktarım her sahnenin sabit montaj durumunu içerir.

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
