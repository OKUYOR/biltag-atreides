# Soru Kâğıdı Girişi

**Amaç:** Fotoğraf, Word veya PDF'ten onaylı soru metni elde etmek. Gereksinimler: FR-10 … FR-14.

## Akış
1. Dosya gelir; tür ve boyut kontrol edilir.
2. `.docx` → python-docx. `.pdf` → pypdf; sayfada metin yoksa görüntüye çevrilip OCR'a gider. Fotoğraf → eğiklik ve gölge düzeltme → PaddleOCR.
3. "Ad Soyad", "Okul", "Sınıf", "No" satırları ayıklanır.
4. Metin soru numaralarından (`1.`, `1)`, `Soru 1`) bölünür; `A) B) C) D)` satırları şık olur.
5. Öğretmen fotoğrafla metni yan yana görür, düzeltir, onaylar. Sayılar vurgulanır.
6. Fotoğraf silinir.

## Sınırlar
- OCR'ın yanlış okuduğu sayıyı denetim **yakalayamaz**; iki metin de aynı yanlıştan türer. Bu yüzden 5. adım atlanamaz.
- Şekil, grafik, tablo veya alt alta kesir içeren soru "elle kontrol" işareti alır.

## Hata
Okunamayan fotoğraf → "Daha aydınlık ve düz çekin" mesajı ve elle yazma seçeneği.

## Test
10 fotoğraflık set ([Test Stratejisi](../09-test-stratejisi.md)), başlık ayıklama, soru ve şık bölme.
