# Risk Kaydı

Olasılık/Etki: D=düşük, O=orta, Y=yüksek.

| # | Risk | O | E | Önlem | Durum |
|---|---|---|---|---|---|
| R1 | Salonda internet kesilir, LLM API'ye ulaşılamaz | O | Y | Demo soruları için kaydedilmiş yanıtlar (kayıttan oynatıldığı ekranda yazar), telefon interneti yedek, demo videosu | Açık |
| R2 | Model iki metnin işlemini de aynı biçimde yanlış çıkarır, hata kaçar | O | Y | Ayrı çağrı, kodla hesap, öğretmen onayı, bozma setiyle ölçüm; "hatasız" iddiası yok | Açık |
| R3 | Doğru uyarlama boşuna durur, öğretmen bıkar | O | O | 2 yeniden üretim, elle düzeltme, asıl soruyu kullanma; oran ölçülür | Açık |
| R4 | OCR sayıyı yanlış okur; iki metin de aynı yanlışla geçer | O | Y | Denetim bunu yakalayamaz. Öğretmenin metin onayı zorunlu; fotoğraf ve metin yan yana | Açık |
| R5 | Öğrenci bilgisi soru metniyle dışarı sızar | D | Y | Başlık satırları ayıklanır, metin onayı, gövdede ad arayan test | Açık |
| R6 | Kapsam 36 saate sığmaz | Y | Y | Önce çekirdek zincir; kesilecekler sırası [Yol Haritası](10-yol-haritasi.md) | Açık |
| R7 | Öğrenci × soru çağrıları API hız sınırına takılır veya yavaşlar | O | O | Paralel çağrı sınırı, sağlayıcı seçiminde hız sınırı ölçütü, demoda 2 öğrenci ve 5 soru | Açık |
| R8 | Aynı ayarlı iki öğrenciye farklı metin çıkar | O | D | Öğrenci başına ayrı üretim bilinçli karar; ikisi de denetimden geçer | Kabul |
| R9 | PDF'te ş, ğ, İ bozuk çıkar | O | O | Liberation Sans gömülür, #2'de denenir | Açık |
| R10 | Sayfa yanlış parçalanır: resim soru sanılır veya metin kesilir | Y | Y | Tanınmayan her şey özgün kalır; öğretmen önizlemede görür ve soruyu "değiştirme" yapar; 10 farklı kâğıtla ölçüm | Açık |
| R11 | Jüri "ChatGPT de yapıyor" der | Y | O | Canlı bozma gösterisi; fark sadeleştirme değil denetim | Açık |
| R12 | Salon ağı telefon ile laptopu ayırır | O | O | Erişim noktası yedeği, dosyayı laptoptan yükleme | Açık |
| R13 | Üç agent aynı dosyayı değiştirir, birleştirme çakışır | O | O | Her kolun kendi klasörü, router'ların otomatik taranması, ortak dosyaların tek sahibi | Açık |
| R14 | Agent'ın yazdığı kod okunmadan birleşir | Y | Y | Her issue'da çalıştırılabilir bitti ölçütü; kişi komutları kendisi çalıştırmadan birleştirmez | Açık |
| R15 | Eğik, gölgeli veya buruşuk fotoğraf çıktıya da yansır | O | O | Düzleştirme ve gölge temizleme, kötü fotoğrafta yeniden çekme uyarısı; PDF daha temiz yedek yol | Açık |
| R16 | Yeni yazı (Arial benzeri, 14 punto) özgün yazı tipinden farklı durur | Y | D | Punto özgünden küçük olmaz; siyah beyaz baskı; 2 metre denemesi. Yazı tipini taklit etmek kapsam dışı | Kabul |

## Açık kararlar
- [ ] LLM sağlayıcısı ve modeli: 20 soruluk setle, ilk 4 saatte ([Teknik Mimari](03-teknik-mimari.md))
- [x] Diğer tüm kararlar: [Karar Kaydı](12-karar-kaydi.md)
