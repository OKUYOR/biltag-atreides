# Soru Kâğıdı Girişi

**Amaç:** Herhangi bir boş soru kâğıdından onaylı soru metnini **ve sayfanın parçalarını** çıkarmak. Gereksinimler: FR-10 … FR-14, FR-17. Word: FR-16.

## Akış (fotoğraf ve PDF)
1. Dosya gelir; tür ve boyut kontrol edilir.
2. Fotoğraf düzleştirilir, gölge ve kâğıt rengi beyaza çekilir. PDF sayfası 300 dpi görüntüye çevrilir.
3. Metin ve yeri: PDF'te metin varsa dosyadan, yoksa PaddleOCR'dan.
4. Sorular numaradan bulunur (`1.`, `1)`, `Soru 1`). Sayfa parçalara ayrılır.
5. Öğretmen özgün sayfa ile metni yan yana görür, düzeltir, istemediği soruyu "değiştirme" yapar, onaylar.
6. Özgün dosya ve görüntüler en geç 24 saatte silinir.

## Parçalar
| Tür | Ne | Çıktıda |
|---|---|---|
| `soru` | Yalnızca soru metninin kapladığı dikdörtgen. Şık, resim ve tablo içermez | Yeni metin yazılır |
| `koru` | Geri kalan her şey: başlık, logo, ad satırı, resim, tablo, şıklar | Özgün görüntü aynen basılır |

- Emin olunmayan her şey `koru` olur. Yanlış tanıma en kötü durumda soruyu **değişmeden** bırakır.
- Parçalar **okuma sırasıyla** listelenir: önce sol sütun yukarıdan aşağı, sonra sağ sütun.
- Soru metni iki yere bölünmüşse (sütun veya sayfa değişimi) her yer aynı `soru_id` ile ayrı bir `soru` parçası olur.
- Parçalar üst üste binmez ve sayfadaki bütün izleri kapsar. Sütunları ayıran uzun çizgiler atılır.
- Sayfa dibindeki numara ve alt bilgi `sabit` işaretlenir, aşağı kaymaz.
- `soru` parçasının genişliği, metnin yanında boşluk varsa sütun sınırına kadar genişletilir; yanında resim varsa resme kadar.
- Tek ve iki sütunlu sayfa desteklenir.

## Word
`.docx` dosyasında sayfa parçası yoktur; soru paragrafları dosyanın içinde değiştirilir (#15). O iş bitene kadar `.docx` 415 döner ve "PDF olarak kaydedip yükleyin" denir.

## Sınırlar
- OCR'ın yanlış okuduğu sayıyı denetim **yakalayamaz**; bu yüzden 5. adım atlanamaz.
- Sorusu resmin içinde olan, çerçeveli veya el yazılı kâğıt güvenilir ayrılamaz; o kısımlar özgün kalır.

## Hata
Okunamayan fotoğraf → "Daha aydınlık ve düz çekin". Hiç soru bulunamazsa "Soru bulunamadı" denir.

## Test
[Test Stratejisi](../09-test-stratejisi.md) içindeki kâğıdı koruma testleri ve 10 kâğıtlık set.
