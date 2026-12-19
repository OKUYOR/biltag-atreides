# Proje Genel Bakış

## Tek cümle
Öğretmen boş soru kâğıdının fotoğrafını çeker; sistem disleksili öğrencinin okuyabileceği hâlini hazırlar ve **sorunun bozulmadığını denetler**.

## Yarışma
BİLTAG Hackathon 2026, Eğitim Eşitliğinde Yapay Zekâ · 19-20 Aralık 2026, Elazığ, 36 saat
Alt Tema 1: Engelsiz Erişim > Erişilebilir Öğrenme · Odak sorusu: "Kim dışarıda kalıyor?"

## Sorun
Disleksili çocuk matematiği bilebilir ama uzun soruyu okuyamaz, boş bırakır. "Matematiği zayıf" sanılır. Öğretmenin her ders için ona ayrı kâğıt hazırlamaya vakti yetmeyebilir.

## Amaç
Çocuğun, sınıfıyla **aynı soruyu aynı zorlukta** çözebilmesi. Öğretmene zaman kazandırmak amaç değil, araç.

## Çözüm
1. Öğretmen elindeki **herhangi bir** boş soru kâğıdının fotoğrafını çeker ya da PDF/Word dosyasını yükler. Soruları biz üretmeyiz.
2. Sunucudaki OCR metni okur, öğretmen okunan metni onaylar.
3. Öğretmen kâğıdın hazırlanacağı öğrencileri seçer. Her öğrencinin kâğıdı kendi ayarlarına göre ayrı üretilir.
4. Uzun cümleler kısa cümlelere bölünür.
5. Denetim: iki hâlin sayıları, işlemi ve cevabı karşılaştırılır. Farklıysa kâğıt durdurulur.
6. Öğretmen eski ve yeni hâli yan yana görüp onaylar.
7. Öğretmenin **kendi kâğıdı** çıkar: yalnızca soru metinleri değişmiştir. Başlık, logo, resim, tablo ve şıklar yerinde durur. Sınıf özgün kâğıdı kullanır.

## Örnek
- **Önce:** "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"
- **Sonra:** "Ali'nin 48 cevizi var. 15 cevizi kardeşine verdi. Kaç cevizi kaldı?"
- Cevap ikisinde de 33. "Verdi" yerine "aldı" yazılırsa 63 çıkar, sistem yakalar. Veri hâli: [Örnek JSON Çıktısı](11-ornek-json.md)

## Öne çıkan özellikler
- **Hata yakalama:** asıl fark ([Denetim](moduller/denetim.md))
- **Kimse fark etmesin:** uyarlanmış kâğıt, sınıfın kâğıdının kendisidir; uzaktan aynı görünür, çocuk damgalanmaz ([Kâğıt Çıktısı](moduller/kagit-ciktisi.md))

## Mevcut çözümlerden farkı
| Çözüm | Ne yapar | Öğretmene kalan |
|---|---|---|
| Word | Düzeni yapar | Sadeleştirme ve kontrol |
| ChatGPT | Sadeleştirir | Doğruluk kontrolü |
| Oogmatik, iEducate | Disleksiye uygun kâğıt üretir | Benzer bir denetime rastlamadık, ama tam incelemedik |

## Hedef kullanıcı
- **Kullanan:** özel eğitim eğitimi almamış, sınıfında kaynaştırma öğrencisi olan öğretmen (ör. 4. sınıf öğretmeni Mehmet).
- **Yararlanan:** disleksili kaynaştırma öğrencisi.

## Kapsam
**İlk sürüm (36 saat):** 3-4. sınıf matematik problemleri · disleksi · web sitesi · fotoğraf, Word ve PDF girişi · öğretmen hesabı ve öğrenci kaydı · öğrenci başına ayrı kâğıt · denetim · öğretmenin işaretlerinden ayar önerisi.
**Sonra:** otizm ve hafif zihinsel yetersizlik profilleri · fen ve sosyal bilgiler · sesli okuma (MP3) · kazanımdan soru üretme · sunucuda çalışan yerel model.
**Kapsam dışı:** teşhis, RAM raporu değerlendirme, öğrenci takibi (gelişim grafiği, geçmiş, not), sohbet botu, e-Okul/MEBBİS aktarımı, çoklu okul yönetimi.

## Sayılar
| Sayı | Ne | Kaynak |
|---|---|---|
| ~385.000 | Genel okullardaki özel gereksinimli öğrenci | MEB |
| 4,5 saat | Öğretmenin haftalık ders hazırlığı (OECD ort. 7,4) | TALIS 2024 |
| ~12 dk | Ders saati başına hazırlık | Bizim hesabımız |
| 25 dk > 3 dk | Kâğıt hazırlama süresi | **TAHMİN, ölçülmedi** |

## Başarı ölçütleri (yarışma)
- Ceviz örneği fotoğraftan çıktıya kadar canlı çalışır.
- Bilerek bozulan soru ("aldı") jürinin önünde durdurulur.
- İki farklı ayarlı öğrenci için iki ayrı kâğıt çıkar.
- 25 dk > 3 dk tahmini en az bir gerçek ölçümle sınanır.
