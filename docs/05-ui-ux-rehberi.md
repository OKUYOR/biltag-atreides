# UI-UX Rehberi

## İlkeler
- Öğretmenin vakti az: ana akış 3 adım (yükle → okunan metni onayla → kâğıdı onayla).
- Sistem bir şeyi durdurduğunda **nedenini** sade Türkçe ve sayılarla söyler: "48 - 15 = 33 idi, 48 + 15 = 63 oldu."
- "Doğru", "kesin" gibi güvence dili kullanılmaz; "denetimden geçti, son karar sizin" denir.
- Arayüzde "disleksi" veya tanı adı geçmez; "okuma desteği" denir. Ekran sınıfta açık kalabilir.
- Durum yalnızca renkle anlatılmaz; simge ve metin de bulunur.
- Yükleme ekranı telefona, yan yana karşılaştırma bilgisayara göre tasarlanır; telefonda alt alta dizilir.
- Her listede yükleniyor, hata ve boş durumu bulunur. Arayüz dili Türkçe.

Görsel tasarım, temalar, yazı tipi ayarı, erişilebilirlik ölçütleri ve animasyonlar: [Arayüz Tasarımı](moduller/arayuz-tasarimi.md).

## Ekranlar (10)
| # | Ekran | İçerik |
|---|---|---|
| 1 | Giriş / kayıt | E-posta, parola |
| 2 | Ana sayfa | "Yeni kâğıt" düğmesi, son kâğıtlar |
| 3 | Öğrenciler | Liste, ekle |
| 4 | Öğrenci detayı | Ad, sınıf, BEP belgesi, ayar formu, sil |
| 5 | Kâğıt yükle | Dosyayı sürükleyip bırak veya tıklayıp seç (telefonda ayrıca "Fotoğraf çek"), öğrencileri işaretle |
| 6 | Okunan metin | Özgün sayfa ve sorular yan yana; metni düzelt, istemediğin soruyu "değiştirme" diye işaretle, onayla. "Dışarıya yalnızca bu metin gidecek" ve "N soru bulundu, gerisi olduğu gibi kalacak" notları |
| 7 | Karşılaştır ve onayla | Öğrenci sekmeleri; solda asıl, sağda yeni hâl, altında denetim satırı. Durdurulan soruda 3 seçenek: düzelt, yeniden üret, asıl soruyu kullan |
| 8 | Yazdır | Her öğrencinin kâğıdını özgün kâğıtla yan yana önizleme, PDF (Word kaynaklıysa .docx). Özgün dosyanın ne zaman silineceği yazar |
| 9 | Soru işaretleme | Her soru için doğru / yanlış / boş, ardından ayar önerisi |
| 10 | Ayarlar | Tema (açık, koyu), yüksek kontrast, hareketi azalt, okuma desteği yazı tipi (OpenDyslexic), önizleme |

"Dışarı giden veri" üst çubukta açılır paneldir: gönderilen metin, bayt sayısı, "öğrenci adı gönderilmedi".

## Öğrenci ayar formu
| Soru | Seçenek | Varsayılan |
|---|---|---|
| Bir cümle en fazla kaç kelime olsun? | 4 / 6 / 8 / 10 / 12 | 10 |
| Yazı tipi | Arial / Verdana | Arial |
| Punto | 14 / 16 / 18 | 14 |
| Satır aralığı | 1,5 / 2 | 1,5 |
| Harf ve kelime aralığı | Açık / kapalı (harf arası puntonun %12'si, kelime arası %30'u kadar artar) | Kapalı |
| Cümleler arası boşluk | Açık / kapalı (yarım satır) | Kapalı |
| Sayıları kalın yaz | Açık / kapalı | Kapalı |
| Renkli hece | Açık / kapalı | Kapalı |
| OpenDyslexic | Açık / kapalı | Kapalı |

Formun üstünde üç ön ayar düğmesi vardır: **Az destek** (10 kelime, 14 punto, 1,5), **Orta destek** (8, 16, 1,5, harf ve kelime aralığı), **Çok destek** (6, 18, 2, harf ve kelime aralığı, cümleler arası boşluk). Sayıları kalın yazma hiçbir ön ayarda açılmaz. Yalnızca alanları doldurur; seçilen düzey kaydedilmez, tanı sorulmaz.

Kelime sınırı dışındaki ayarlar varsayılandan saparsa "Bu kâğıt sınıfınkinden farklı görünecek" uyarısı çıkar.

## Kâğıt görünümü
Kurallar: [Kâğıt Çıktısı](moduller/kagit-ciktisi.md).

## Demo senaryosu (3 dakika)
1. Ceviz sorusu, okul başlığı ve bir resim bulunan boş kâğıdın fotoğrafı telefonla çekilir.
2. Okunan metin onaylanır; "dışarı giden veri" paneli gösterilir.
3. İki öğrenci seçilir, iki ayrı uyarlama yan yana gelir.
4. Yeni metin elle "15 cevizi kardeşinden aldı. Kaç cevizi oldu?" yapılır ("kaldı" bırakılırsa metin belirsizleşir, deneme güvenilmez olur); sistem kâğıdı durdurur ve 33 ile 63'ü gösterir.
5. Düzeltilip onaylanır. Öğretmenin özgün kâğıdı ile uyarlanmış kâğıt yan yana uzaktan gösterilir: "Hangisi farklı?"
