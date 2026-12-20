# Karar Kaydı

İlk fikir notu, SRS 1.0 ve sonradan eklenen öğrenci kaydı isteği birbiriyle çelişiyordu. Aşağıdaki kararlar **19 Aralık 2026**'da verildi. SRS ile bu not çelişirse **bu not geçerlidir**.

## Verilen kararlar
| # | Konu | Çelişki | Karar |
|---|---|---|---|
| K1 | Ad | Klasör "BEB", belgeler "BEP" | **BEP-Köprü** (Bireyselleştirilmiş Eğitim Programı) |
| K2 | Profiller | Fikir: yalnızca disleksi. SRS: 3 profil | **Önce disleksi.** Otizm ve hafif zihinsel yetersizlik sonra |
| K3 | LLM | Fikir: web sitesi. SRS: yerel model, internetsiz | **Dış API.** Sağlayıcı açık |
| K4 | Sunucu | SRS: okul ağı | **OCR ve kayıtlar kendi sunucumuzda.** Yarışmada laptop, sonra okul bilgisayarı |
| K5 | Öğrenci kaydı | Fikir: ad sorulmaz. Ek istek: ad, sınıf, BEP | **Kayıt var, sunucuda kalır**, dış API'ye gitmez |
| K6 | BEP okuma | Belge kime yorumlatılacak | **Öğretmen formu doldurur**; belge yalnızca ek olarak durur |
| K7 | Fotoğraf | "YZ'ye yalnızca metin gider" ama girdi fotoğraf | **Sunucuda PaddleOCR**; fotoğraf dışarı gitmez, en geç 24 saatte silinir |
| K8 | Görünüm | Fikir: iki kâğıt aynı. SRS: renkli hece, OpenDyslexic | **Aynı görünüm** (bkz. K16); ikisi isteğe bağlı ve uyarılı |
| K9 | Denetim | Fikir: sayı, işlem, cevap. SRS: ayrıca YZ puanı ≥ 8/10 | **Kod durdurur, YZ yalnızca uyarır.** Puan yok |
| K10 | Çoklu öğrenci | Yeni istek | **Öğrenci başına tamamen ayrı** üretim ve kâğıt |
| K11 | Ek özellikler | SRS geniş | İlk sürüme **Word/PDF yükleme** ve **çözülmüş kâğıttan öneri**. MP3 ve kazanımdan üretim sonra |
| K12 | Çözülmüş kâğıt | "Öğrenci takibi kapsam dışı" | **Öğretmen doğru/yanlış/boş işaretler**; geçmiş tutulmaz. Fotoğraftan boş/dolu algılama K16 ile kalktı, çünkü kutuların yeri artık bilinmez |
| K13 | Giriş | SRS'te yok | **Öğretmen hesapları**, yönetici rolü yok |
| K14 | Ekip | | 3 kişi: A selimdmrc0 (denetim), B Mustafayildiiz (arayüz), C 10sinan (altyapı) |
| K15 | Çalışma biçimi | | Her turda kişi başına bir GitHub issue'su; kişi issue'yu agent'ına yaptırır, inceler, birleştirir, sıradakine geçer |
| K16 | Çıktı kâğıdı | İlk plan bütün kâğıdı kendi şablonumuzda yeniden basıyordu | **Öğretmenin kendi kâğıdı korunur**, yalnızca soru metinleri yerinde değişir. Sınıf özgün kâğıdı kullanır, ○ işareti kalktı |
| K17 | Verdana ayarının yazı tipi | Belgede yoktu; Verdana'nın dağıtım izni yok | Ayarda **Verdana** seçilince kâğıda **DejaVu Sans** basılır (2026-12-19) |
| K18 | Arayüz tasarımı | İlk rehber görünüm, tema ve hareket tanımlamıyordu | **[Arayüz Tasarımı](moduller/arayuz-tasarimi.md) geçerlidir:** sade arayüz, siyah ve gri tonlar (mavi yok), WCAG 2.2 AA, açık ve koyu tema, ikisinde de yüksek kontrast, OpenDyslexic arayüz ayarı, sayılan animasyonlar, Ayarlar ekranı (2026-12-19) |
| K19 | Figma ile arayüz belgesi farkı | [Arayüz Tasarımı](moduller/arayuz-tasarimi.md): Figma taslaktır, yazı tipi Andika, mıknatıslı düğme yok | **Figma ile belge çelişirse Figma geçerlidir.** Arayüz yazı tipi Inter; mıknatıslı düğmeler ve ögelerin sırayla geldiği sayfa açılışı eklendi (hareket azaltılınca kapalı); alt haptaki düğmeler 640 px ve üstünde 40 px (Figma'da 46). Diğer K18 kuralları geçerli kalır (2026-12-20) |
| K20 | LLM sağlayıcısı | K3: "Dış API, sağlayıcı açık". Ölçüm Gemini ücretsiz katmanıyla yapılmıştı | **EVREN, `qwen3.8-flash-next`** (yurt içi, OpenAI uyumlu; kod değişmedi). Bozma setinde tek koşu: yakalanan bozuk 19/20, boşuna durdurulan doğru 0/20, 6 soruluk sayfa 38 sn. Aynı prompt ile Gemini 20/20, 0/20, 61 sn (48 sn'si hız sınırı beklemesi). Kaçan soru (s08), Gemini'nin ilk ölçümünde de kaçmıştı. `deepseek-v4.1-flash` ve `glm-5.3` 20 soruyu 8 dakikada bitiremedi (2026-12-20) |
| K21 | Okuma ayarı seçenekleri | Kelime 6/8/10, punto 14/16, satır aralığı sabit 1,5 | Kelime **4/6/8/10/12**, punto **14/16/18**, satır aralığı **1,5/2**; "Az / Orta / Çok destek" ön ayarları yalnızca formu doldurur, tanı veya düzey saklanmaz. Varsayılanlar değişmedi. Ayrıca harf ve kelime aralığı, cümleler arası boşluk ve kalın sayılar seçenekleri (hepsi varsayılan kapalı); eski veritabanına sütunlar açılışta eklenir (2026-12-20) |

## Kararların SRS'te değiştirdiği yerler
- **FR-05 ve "0 bayt" göstergesi:** LLM dışarıda olduğu için bu iddia doğru olmaz. Yerine giden metni aynen gösteren panel geldi.
- **NFR-01 ve "%100 KVKK":** "Öğrenci bilgisi dışarı çıkmaz, soru metni çıkar" olarak daraltıldı.
- **NFR-03 (uçak modu):** uyarlama internet ister. PWA ve internetsiz çalışma ilk sürümden çıktı.
- **NFR-04 (3 tıklama):** iki zorunlu onay yüzünden "3 adım" oldu.
- **FR-02.3 (şık azaltma, ipucu):** "aynı soru, aynı zorluk" amacıyla çelişir. Hafif zihinsel yetersizlik profili ele alınırken yeniden kararlaştırılacak.
- **Kumru-2B, gemma4:e2b, EMA Lightning:** ilk sürümde yok.

## Varsayımlar
Sorulmadı, işi ilerletmek için seçildi. İtiraz olursa burada değişir.
| # | Varsayım | Neden |
|---|---|---|
| V1 | Veritabanı SQLite | Tek sunucu, az kullanıcı, kurulumsuz |
| V2 | En çok 2 yeniden üretim, sonra durdurma | Süreyi sınırlar |
| V3 | Durdurulan soruda öğretmen kararı zorla geçiremez; düzeltir, yeniden üretir veya asıl soruyu kullanır | Denetim anlamını korur |
| V4 | Uyarlanmış kâğıdın alt köşesinde küçük □ ve sıra numarası | Öğretmen hangi kâğıdın kime ait olduğunu ad yazmadan bilir |
| V5 | Veritabanında ve ekranda "disleksi" yerine "okuma desteği" | Tanı saklamamak ve ekranda göstermemek için |
| V6 | Ayar önerisi eşikleri ([Çözülmüş Kâğıttan Öneri](moduller/cozulmus-kagittan-oneri.md)) | Pedagojik dayanağı yok; bir özel eğitim öğretmenine sorulmalı |
| V7 | Özgün dosya 24 saat tutulur | Çıktı özgün sayfadan kurulduğu için bir süre gerekir. Boş kâğıtta öğrenci bilgisi yoktur |
| V8 | Aynı öğrenci için yeniden uyarlamada eski sonuç ve onay silinir; metin değişirse bütün uyarlamalar silinir | Onaylı kâğıt ile metin hiçbir zaman ayrı düşmez |
| V9 | Tarayıcı arka uca web sunucusu üzerinden ulaşır | Telefondan ek ayar olmadan çalışır |
| V10 | Yeni metnin puntosu, öğrencinin ayarı ile özgün puntonun büyüğüdür | Metin özgünden küçük olmaz |
