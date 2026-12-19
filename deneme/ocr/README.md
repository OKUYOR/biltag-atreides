# OCR ve parça ölçümü

`olc.py`, bir klasördeki boş kâğıtları sunucudaki hatla (`backend/app/girdi`) aynı şekilde okur;
her kâğıt için bulunan soru sayısını, sayı hatasını, Türkçe harf hatasını ve süreyi tablo olarak
basar. Her sayfa için parçaları renkli çizen bir önizleme PNG'si üretir. Dosyalar hiçbir yere
gönderilmez.

## Kurulum
```bash
cd backend && pip install -e ".[ocr]"
```
İlk çalıştırmada PaddleOCR model dosyalarını (`PP-OCRv5_mobile_det`,
`latin_PP-OCRv5_mobile_rec`) bir kez indirir; kâğıt görüntüsü gönderilmez.

## Kullanım
```bash
# Gerçek kâğıtlar: bu klasör git'e girmez
python deneme/ocr/olc.py deneme/ocr/fotograflar
python deneme/ocr/olc.py deneme/ocr/fotograflar --metin   # okunan soruları da yaz
```
Hata ölçmek için kâğıdın yanına `<dosya adı>.beklenen.txt` koyun; her satır numarasıyla bir soru:
```text
1. 48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?
```

| Sütun | Anlamı |
|---|---|
| `soru` | Bulunan soru sayısı (`bulunan/beklenen`) |
| `sayi_hatasi` | Beklenen ve okunan metinde eksik + fazla sayı |
| `tr_harf_hatasi` | Hizalanan metinde yanlış, eksik veya fazla ş ğ ı İ ç ö ü (büyük/küçük) |
| `elle` | Elle kontrole düşen (kesirli, güvenilmez okunan) soru sayısı |
| `sure_sn` | Kâğıt başına süre; model yükleme ayrıca yazılır |

Önizleme (`KLASOR/onizleme/<ad>-s<no>.png`): yeşil `soru` (yanında `S<sıra>`), mavi `koru`,
turuncu `sabit`, kırmızı atılan sütun ayırma çizgisi. Parça numarası okuma sırasıdır.

## Sentetik deneme
Gerçek kâğıt yokken hattı denemek için:
```bash
python deneme/ocr/ornek_uret.py /tmp/ornek-kagitlar
python deneme/ocr/olc.py /tmp/ornek-kagitlar
```
Bu kâğıtlar uydurmadır ve ölçüm yerine geçmez. Repoya gerçek öğrenci adı olan kâğıt veya ders
kitabı sayfası konmaz.

## Bilinen sınırlar
- `latin_PP-OCRv5_mobile_rec` büyük noktalı İ'yi çoğu zaman küçük `i` okur. Cümle başındaki ve
  tamamı büyük harfli kelimedeki `i` kodla düzeltilir; cümle içindeki özel ad ("İzmir") düzeltilemez,
  öğretmen metin onayında görür.
- Sayfa başına OCR süresi CPU'da ~10-15 sn'dir (algılama 300 dpi'de, küçültmeden yapılır).
