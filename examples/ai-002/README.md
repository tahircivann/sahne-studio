# Kodlama bitiyor mu? · Sahne Studio

[Tarayıcıda aç](https://tahircivann.github.io/sahne-studio/ai-002.html) veya yerel Studio’da **Şablonlar → Kodlama bitiyor mu?** kartını seç. Tek dosyalık pakette **AI-002-Studio.html** dosyasını güncel masaüstü Chrome veya Edge ile aç. Ücretli servis, hesap, ses modeli veya internet gerekmez.

## İlk kayıt

1. **Ana video** seçiliyken sağdaki cümleyi oku. **Kaydet** düğmesine ya da **R** tuşuna bas. Mikrofon izni ver, sayaç başladıktan sonra konuş. **R** tuşuyla durdur. **Esc** tuşuyla vazgeçersen önceki kayıt korunur.
2. **Dinle** ile kontrol et. Gerekirse **Yeniden kaydet** veya **Ses dosyası seç** ile yalnızca bu cümleyi değiştir. Her cümle için ayrı dosya kullan.
3. **Sonraki** veya yön tuşlarıyla ilerle. **İlk eksik** kaydı olmayan ilk cümleyi açar. Her cümlenin altında hangi Shorts videolarında kullanıldığı yazılıdır.
4. **Kayıtları yedekle** ile sesleri ve senaryoyu birlikte bilgisayarına kaydet. Taşımak için **Yedek aç** kullan. Aynı satırda mevcut bir kayıt varsa içe aktarma öncesinde onay istenir.
5. Üstteki listeden ana videoyu veya beş dikey kurgudan birini seç. **İzle** ile kontrol et. **MP4 indir** seçili kurguyu oluşturur. İşlem sırasında sekmeyi açık tut. Her çıktı için kurguyu ayrı seç. **Altyazı** seçeneği görüntüye yazı ekler. YouTube’a ayrıca altyazı yükleyeceksen yazıyı kapatıp **SRT** indir. **WAV** seçili kurgunun 48 kHz mono sesini verir.

İlk açılışta fon müziği açık, 61 anlatım satırı boştur. Kayıtsız ana kurgu 4 dakika 45 saniye, dikeyler yaklaşık 31–36 saniye sürer. Boş satırlarda yalnızca açıksa fon müziği duyulur. Her sesli cümlenin süresi kayda göre değişir. Bir cümlenin kaydını değiştirirsen bağlı kurguların süreleri ve altyazıları da değişir. Önceden indirdiğin videoları yenilemek için tekrar dışa aktar.

## YouTube’a hazırla

Kayıt yaptığın sekmenin üst çubuğundan **YouTube’a hazırla** düğmesini seç. [GitHub Pages sürümünde doğrudan aç](https://tahircivann.github.io/sahne-studio/ai-002.html#youtube). Farklı bir adreste çalıştıysan **Yedek aç** ile kendi kayıtlarını taşı.

- Açılır listeden ana videoyu veya bir Short’u seç. Kayıt sayısını kontrol et. **İzle** ile sesi dinle ve **MP4 indir** ile seçili videoyu kaydet. Eksik satırlara dönmek için **Cümle kaydına dön** düğmesini kullan.
- Başlığı, açıklamayı, etiketleri ve sabit yorumu düzenle. Her kurgunun düzenlemeleri tarayıcıda ayrı tutulur. Metinleri taşımak için **Metinleri indir · TXT** kullan. Ses yedeği kişisel yayın metni düzenlemelerini içermez.
- Bölümler kayıt sürelerinden hesaplanır. On saniyeden kısa aralıklar birleştirilir. En az üç geçerli bölüm varsa ana videonun açıklamasını kopyalarken veya indirirken zamanlar eklenebilir. Dikey kurgulara zaman listesi eklenmez.
- Önizlemede istediğin kareye gel ve **Bu kareyi kapak olarak indir** düğmesini kullan. JPEG çıktısında altyazı ve oynatma çizgisi bulunmaz.
- **YouTube Studio** bağlantısı yeni sekme açar. Videoyu ve gerekiyorsa SRT dosyasını oradan yükle. Bu uygulama otomatik paylaşım yapmaz.

Şablonun varsayılan yayın metinleri YAML içindeki `youtube` ve `shorts[].youtube` alanlarından gelir. Bölüm isimlerini `scenes[].chapter` ile belirleyebilirsin.

## Fon müziği

**Fon müziği** kutusu ve yanındaki kaydırıcı altı kurguya birlikte uygulanır. Varsayılan düzey %50’dir. Anlatım başlamadan hemen önce müzik 10 dB kısılır. Kısa duraklamalarda da düşük kalır. Mikrofon açıkken, **Dinle** ve **Anlatım · WAV** ile yalnızca konuşma kullanılır. **İzle** ve **MP4 indir** seçilen müzik ayarlarını kullanır. Kayıtlar aynı tarayıcı ve adresteki tüm kurgularda ortaktır.

Müzik bu bölüm için Sound ile üretilen 80 saniyelik özgün, sözsüz bir döngüdür. Dosya pakete gömülüdür. Çalmak ve dışa aktarmak için abonelik ya da harici müzik servisi gerekmez. YAML içindeki `music` alanı açma, ses düzeyi, anlatımda kısma, giriş ve çıkış sürelerini belirler. `offsets` sırasıyla ana video ve beş dikey kurgunun döngü içindeki başlangıç saniyeleridir.

## Ses ve gizlilik

- Mikrofonu ağızdan yaklaşık bir karış uzakta, hafif yana çevirerek tut. Seviyeyi kontrol et. Yüksek ses uyarısı alırsan uzaklaş. Filtre, kayıtta oluşmuş sert bozulmaları tamamen gideremez.
- Tarayıcı düşük frekansları süzer, konuşma düzeyini dengeler, uygun kısa dijital kesintileri onarmayı dener, boş kenarları kısaltır, tıklamaları önlemek için kısa geçişler uygular ve tepe seviyesini sınırlar. Cümle arası paylar YAML dosyasındaki lead ve tail ayarlarından gelir.
- Mikrofon engellenirse site iznini kontrol et. Yerel sunucuyu kullanmak için depo dizininde `python studio.py --open` çalıştırabilir veya kayıt için başka bir uygulamadan ses dosyası seçebilirsin.
- Kayıtlar tarayıcıdaki IndexedDB alanında saklanır. Adres, cihaz, tarayıcı veya profil değiştiğinde görünmeyebilir. Kapatmadan önce özel **.sahne** dosyanı indir. Site verilerini silmek yerel kopyayı da siler. Kişisel ses dosyalarını ve yedeği GitHub’a yükleme.
- Video çıktısı tarayıcının WebCodecs desteğini kullanır. H.264 ve destekleniyorsa AAC, aksi durumda Opus kullanılır. Sesli çıktıda kodlayıcı eksikse başka bir masaüstü tarayıcısı dene. WAV ve SRT ayrı alınabilir.

## Şablon ve yeniden üretim

**YAML indir** sadece metin ve kurgu tanımını verir. Ana dosya `examples/ai-002/bolum.yaml`. Yeni bir proje için farklı bir `id` kullan. Her cümlenin anahtarını benzersiz tut. Bir satırı yeniden sıralarken anahtarı koru. Metni değiştirirsen eski ses yanlışlıkla eşlenmez. `shorts[].cues` ana kurgudaki cümlelerin anahtarlarını sırayla kullanır. Ekrandaki başlık, bölüm etiketi, temel süre, görsel türü ve metinler YAML ile belirlenir. Mevcut animasyon türleri ve çizim içi örnekler `web/tech.js` içinde tanımlıdır. VS Code ekranı temsili bir çizimdir.

Tek HTML üretmek için depo kökünde `python tools/portable.py` çalıştır. Çıktı `dist/ai-002.html`. Kişisel kayıtlar dahil edilmez. Kurguları doğrulamak için `node tests/tech.cjs` kullan.

Fon müziğiyle toplu render isteğe bağlıdır. Sessiz görüntü için YAML dosyasında `music.enabled` değerini `false` yap. Node.js, Python 3, fontTools, FFmpeg ve @napi-rs/canvas gerektirir.

```sh
python3 -m pip install fonttools
npm install --no-save --package-lock=false @napi-rs/canvas@0.1.100
node tools/render-tech.cjs output proof
node tools/render-tech.cjs output all 24 1080
```

Son komutta `all` yerine ana video için `0`, Shorts için `1`–`5` kullanabilirsin. Son parametre olarak farklı YAML yolu verilebilir. Sesli çıktı için kayıt stüdyosunu kullan.

Açık kaynak bileşenler Manrope (OFL), js-yaml (MIT) ve mp4-muxer 5.2.2 (MIT). Lisanslar web dizininde ve taşınabilir HTML dosyasında bulunur. Senaryo kaynakları YAML içindedir.
