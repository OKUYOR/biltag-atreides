# Arayüz Tasarımı

Arayüz bu belgedeki kurallara ve Figma taslağına göre yeniden düzenlenecek. Karar: [Karar Kaydı](../12-karar-kaydi.md) K18.

Figma: https://www.figma.com/design/JLZsdYUYbmJJIXXtubMKlc/Untitled

Çerçeveler `00a`'dan `06`'ya kadar adlandırılmıştır. Her ekranın `· Koyu`, `· Açık yüksek kontrast` ve `· Koyu yüksek kontrast` kopyası vardır. `Özellik 1` ile `Özellik 6` çerçeveleri yalnızca açık temadadır ve hareketsizdir. Renkler `Tema` adlı değişken koleksiyonundadır. `Hareket ve erişilebilirlik notları` çerçevesi aşağıdaki efekt tablosunun kısa hâlidir.

Figma ölçüleri ve yazı tipi taslaktır. Figma ile bu belge çelişirse bu belge geçerlidir.

## Sadelik kuralları
Arayüz sade olur. Bu kurallar aşağıdaki her şeyden önce gelir.
- Renkler siyah ve gri tonlarıdır. Mavi ve lacivert kullanılmaz.
- Yeşil, sarı ve kırmızı yalnızca durum anlatır. Süs, vurgu veya seçim için kullanılmaz.
- Arka planda renkli ışık lekesi veya renk geçişi yoktur.
- Cam etkisi yalnızca açılır panellerdedir. Üst ve alt çubuk opaktır.
- Animasyon yalnızca bir şeyin değiştiğini gösterir: seçim kayması, yüklenme, onay.
- Her karta simge ve rozet eklenmez. Sıralama boşluk ve yazı büyüklüğüyle kurulur.

## Ekranlar
| Çerçeve | İçerik |
|---|---|
| 00a Giriş | Solda özgün ve uyarlanmış kâğıt örneği, sağda giriş kartı |
| 00b Ana sayfa | Kâğıt önizlemeli kart ızgarası, ilk kart "Yeni kâğıt". Kartta durum rozetsiz, simgesiz düz yazıdır. Yükleniyor, boş ve hata durumları ayrı çerçevelerdedir |
| 00c Öğrenciler | Arama, öğrenci kartları, "Öğrenci ekle" formu |
| 00d Öğrenci detayı | Solda ayarlar, sağda canlı örnek kâğıt, altta Kaydet |
| 01 Kâğıt yükle | Telefon düzeni |
| 02 Okunan metin | "N soru bulundu, gerisi olduğu gibi kalacak" etiketi dahil |
| 03 Karşılaştır ve onayla | Altı denetim satırının tamamı görünür |
| 04 Yazdır | Özgün dosyanın silineceği zaman alt çubukta yazar |
| 05 Soru işaretleme | Sağda özet ve öneri |
| 06 Ayarlar | Tema, yüksek kontrast, hareketi azalt, okuma desteği yazı tipi, önizleme |

"Dışarı giden veri" ayrı sayfa değildir. Üst çubuktaki düğmeden açılan paneldir.

## Erişilebilirlik (WCAG 2.2 AA)
- Metin kontrastı en az 4,5:1. Büyük metin ve denetim sınırları en az 3:1.
- Yüksek kontrast modunda metin en az 7:1. Cam ve gölge yoktur, çerçeveler 2 px.
- Her denetimin görünür odak halkası vardır (3 px). Figma yalnızca birincil düğmede gösterir. Bütün işler klavyeyle yapılabilir.
- Dokunma hedefi en az 24 × 24 px (WCAG 2.5.8). Simge düğmeleri ve telefondaki birincil düğmeler en az 44 × 44 px.
- Durum yalnızca renkle anlatılmaz. Denetim satırında ve durdurulan soruda simge ve metin bulunur. Liste kartında durum yazısı yeter.
- Dar ekranda (320 px) yatay kaydırma olmadan alt alta dizilir.
- Kâğıt önizlemeleri her temada beyaz kalır, çünkü basılacak kâğıdı gösterir.

## Temalar
İki tema vardır: açık ve koyu. "Yüksek kontrast" ayrı bir anahtardır ve ikisine de uygulanır.

| Değişken | Açık | Koyu | Açık yüksek kontrast | Koyu yüksek kontrast |
|---|---|---|---|---|
| zemin | #f4f4f4 | #0f0f0f | #ffffff | #000000 |
| yuzey | #ffffff | #1a1a1a | #ffffff | #000000 |
| cizgi | #e4e4e4 | #2e2e2e | #000000 | #ffffff |
| cizgi-guclu | #767676 | #7a7a7a | #000000 | #ffffff |
| murekkep | #171717 | #f2f2f2 | #000000 | #ffffff |
| ikincil | #525252 | #b0b0b0 | #000000 | #ffffff |
| birincil (ana düğme) | #171717 | #f2f2f2 | #000000 | #ffffff |
| birincil-ustu | #ffffff | #111111 | #ffffff | #000000 |
| birincil-zemin (seçili) | #ececec | #2a2a2a | #ffffff | #000000 |
| bar | #e8e8e8 | #262626 | #ececec | #1a1a1a |
| yesil / yesil-zemin | #12633f / #e8f5ee | #6fd3a5 / #15302a | #00422a / #ffffff | #7dffb2 / #000000 |
| amber / amber-zemin | #7a4d00 / #fff4d6 | #f5c565 / #33290f | #4d3000 / #ffffff | #ffd60a / #000000 |
| kirmizi / kirmizi-zemin | #b42318 / #fdd5d1 | #ff9a90 / #3a1d1c | #8a0f07 / #ffffff | #ff8a80 / #000000 |

Bu değerler `web/src/app/globals.css` içindeki eski renklerin yerine geçer.

İlk açılışta sistem teması (`prefers-color-scheme`, `prefers-contrast`) kullanılır. Öğretmenin seçimi cihazda saklanır, sunucuya gitmez.

### Eski renk adlarından yenisine
| `globals.css` adı | Yeni değişken |
|---|---|
| murekkep | murekkep |
| kursun | ikincil |
| cizgi | cizgi. Giriş kutusu ve anahtar kenarlarında cizgi-guclu |
| masa | zemin |
| white (kart zemini) | yuzey |
| white (ana düğme üstündeki yazı) | birincil-ustu |
| mavi | birincil |
| mavi-koyu (üzerine gelme) | birincil-koyu: #404040 (açık yüksek kontrastta da), koyu temalarda #d4d4d4 |
| fosfor (sayı vurgusu) | Sayı kalın yazılır, zemini birincil-zemin |
| fosfor (seçili soru) | birincil çerçeve, birincil-zemin |
| fosfor (uyarı kenarı) | amber |
| fosfor (odak halkası, etkin adım çizgisi) | birincil |
| kirmizi | kirmizi |
| kirmizi-acik | kirmizi-zemin |
| yesil | yesil |

## Yazı tipi
- Arayüz yazı tipi Andika kalır. Figma'daki Inter yer tutucudur.
- Ayarlar ekranında "Okuma desteği yazı tipi" seçeneği vardır: Standart (Andika) veya OpenDyslexic. Dosya `web/public/yazi-tipi/OpenDyslexic-Regular.otf` içinde hazırdır. Figma'da bu font olmadığı için önizleme Atkinson Hyperlegible ile gösterilir.
- "Geniş harf ve satır aralığı" seçeneği: harf aralığı 0,04 em, satır yüksekliği 1,8.
- Bu iki ayar yalnızca arayüzü değiştirir. Kâğıdın yazı tipi öğrenci ayarından gelir.
- Ekranda "disleksi" yazmaz.

## Efektler
| Efekt | Nerede | Nasıl | Hareket azaltılınca |
|---|---|---|---|
| Tema geçişi | Üst çubuktaki tema düğmesi | Yeni tema düğmeden daire olarak büyür, 450 ms. View Transitions API ve `clip-path: circle()` | Anında değişir |
| Liquid glass | Yalnızca açılır paneller | `backdrop-filter` bulanıklık, yarı saydam dolgu. Destek yoksa opak | Aynı kalır. Yüksek kontrastta opak |
| Toggle squash | Bütün anahtarlar | Basılıyken top 22 px yerine 30 px olur, bırakınca yaylanır, 350 ms | Anında değişir |
| Tap pill glide | Üst menü, öğrenci sekmeleri, segmentler | Seçim hapı eski seçenekten yenisine kayar, 250 ms | Anında değişir |
| Origin aware menu | Görünüm menüsü, Dışarı giden veri | Menü, açan düğmenin köşesinden büyür | Anında açılır |
| Search expand | Ana sayfa, Öğrenciler | 44 px simge 280 px arama alanına açılır, 300 ms. Ada göre süzer | Anında açılır |
| Button to progress | Metni oku, Metni onayla, Yeniden üret, PDF indir, Ekle, Giriş yap | Düğme ilerleme durumuna, sonra "Tamam" durumuna döner. Süre gerçek isteğe bağlıdır, sahte bekleme eklenmez | Yalnızca yazı değişir |
| Skeleton handoff | Kâğıt listesi, okunan sorular, yeni hâl sütunu | İskelet kutular aynı yerdeki içeriğe 200 ms çapraz geçer | Anında değişir |
| Hold to confirm | Yalnızca "Öğrenciyi sil" ve "Belgeyi sil" | 1,5 sn basılı tutulur, dolum ve metin görünür. Boşluk veya Enter basılı tutularak da çalışır. Bırakılırsa iptal | Dolum yerine saniye metni |

Kurallar:
- "Hareketi azalt" ayarı açıksa veya `prefers-reduced-motion` varsa son sütun uygulanır.
- Animasyon yalnızca kullanıcı işleminde çalışır. Kendiliğinden dönen animasyon yoktur.
- Magnetic buton, velocity tilt, liquid heart ve düğme üzerine gelme gölgesi kullanılmaz.
- Kâğıdı onayla düğmesinde hold to confirm kullanılmaz. Durdurulan soru varken düğme kapalıdır.

## Ek özellikler
| Figma | Özellik | Kurallar |
|---|---|---|
| Özellik 1 | Kâğıt kaydırıcısı (Yazdır): özgün ve uyarlanmış kâğıt üst üste, çizgiyle karşılaştırılır | Çizgi ok tuşlarıyla ve tek tıklamayla da taşınır. Özgün sayfa görseli yoksa (Word) yan yana görünüm kalır |
| Özellik 2 | Cümle eşleştirme (Karşılaştır): asıl ve yeni cümle numarayla eşlenir | Arka uçtan cümle eşlemesi ister. **Ekiple konuşulmadan kodlanmaz** |
| Özellik 3 | Durdurma anı: eski ve yeni işlem büyük yazıyla alt alta | Sayılar ve işlem kodun denetim sonucundan gelir, arayüzde hesaplanmaz. Veri yoksa sorulur |
| Özellik 4 | Canlı kâğıt önizlemesi (Öğrenci detayı) | Ayar değişince örnek kâğıt güncellenir, ne değiştiği yazıyla söylenir |
| Özellik 5 | Geri al (Karşılaştır): düğme ve Ctrl+Z | Yalnızca kâğıt onaylanmadan önce. Durdurulmuş metni geçirmenin yolu olmaz. Arka uç desteği yoksa sorulur |
| Özellik 6 | Klavye ile gezinme (Karşılaştır): ↑ ↓ soru değiştirir, Enter düzeltir, ? kısayolları açar | Kısayollar yalnızca odak soru listesindeyken çalışır. Düğme odaktayken Enter o düğmeyi çalıştırır |

## Liste durumları
Her listede yükleniyor (iskelet), boş ve hata durumu bulunur. Hata durumunda "Yeniden dene" düğmesi vardır.

## Figma'nın gösteremedikleri
Camın gerçek bulanıklığı ve dairesel tema geçişi Figma'da oynamaz. Bunlar için yukarıdaki tablo geçerlidir.
