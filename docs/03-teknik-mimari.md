# Teknik Mimari

## Bileşenler
```
[Telefon / bilgisayar tarayıcısı]
        ⇅ yerel ağ (HTTP, okulda HTTPS)
[SUNUCU: Next.js arayüz · FastAPI · PaddleOCR · SQLite + dosya klasörü]
        ⇅ HTTPS: yalnızca onaylı soru metni + sayısal ayarlar
[Dış LLM API (sağlayıcı açık)]
```
| Bileşen | Sorumluluk |
|---|---|
| Tarayıcı | Fotoğraf seçme, metin onayı, yan yana karşılaştırma, sayfa parçalarından PDF kurma. Denetim kararı **vermez** |
| FastAPI | Hesap, öğrenci kaydı, uyarlama hattı, denetim, LLM çağrısı |
| PaddleOCR | Fotoğraf → metin ve metnin sayfadaki yeri, sunucunun içinde |
| SQLite + dosya klasörü | Kayıtların tek doğruluk kaynağı; BEP belgeleri şifreli dosya olarak |
| Dış LLM API | Cümle bölme, işlem çıkarma, uyarı notu. Cevap hesaplamaz, karar vermez |

## Temel tasarım kararları
1. **LLM dışarıda, OCR ve kayıtlar sunucuda.** Dış API'ye giden istekte öğrenci kimliği yoktur.
2. **LLM tek bir arayüzün arkasında.** `LLM_SAGLAYICI`, `LLM_TABAN_ADRES`, `LLM_MODEL` ve `LLM_ANAHTAR` ortam değişkenidir. Kod OpenAI uyumlu `/chat/completions` ucuna bağlanır (`backend/app/llm`), bu yüzden sağlayıcı değiştirmek yalnızca ayardır. `LLM_SAGLAYICI` sağlayıcının adıdır ve çıktıdaki `uretim.saglayici` için kullanılır. `LLM_TABAN_ADRES` adresin `/chat/completions` öncesidir (ör. `https://.../v1`). Zaman aşımı ve geçersiz yanıt bir deneme sayılır; API'ye ulaşılamazsa hata `LLM_ULASILAMADI` (502) olur.
3. **Öğretmenin kâğıdı korunur.** Yalnızca soru olarak tanınan metin değişir. Tanınmayan her şey özgün görüntü olarak kalır, böylece yanlış tanıma kâğıdı bozmaz.
4. **Kararı kod verir.** Model yalnızca metin ve işlem ifadesi üretir; cevabı ve karşılaştırmayı kod yapar.
5. **Asıl ve uyarlanmış metin ayrı çağrılarda çözümlenir.** Aynı çağrıda verilirse model ikisini birbirine benzetebilir.
6. **Öğrenci başına ayrı üretim.** Asıl metnin işlemi ise soru başına bir kez çıkarılır, öğrenciden bağımsızdır.

## Uyarlama hattı
```
fotoğraf/PDF → temizlenmiş sayfa + parçalar (soru metni / korunacak) → öğretmen onayı
   → [soru başına 1 kez]        asıl metnin işlemini çıkar
   → [öğrenci × soru]           uyarla → işlemini çıkar → kod denetimi → (gerekirse en çok 2 yeniden üretim)
   → [öğrenci × soru, isteğe bağlı] YZ uyarı notu
   → yan yana onay → özgün sayfa parçaları + yeni metinler → PDF
```
LLM çağrısı sayısı (yeniden üretim hariç): `soru + öğrenci × soru × 3`. Örnek: 5 soru, 2 öğrenci → 5 + 2×5×3 = **35 çağrı**. Uyarı notu kapalıysa 25. Çağrılar paralel gönderilir; sağlayıcının hız sınırı seçimde önemlidir.

## Teknoloji yığını
| Katman | Seçim | Not |
|---|---|---|
| Arayüz | Next.js (React), Tailwind CSS | Telefonda fotoğraf `<input type="file" capture>` ile alınır; canlı kamera erişimi HTTPS isterdi |
| Arka uç | Python 3.12, FastAPI, Pydantic | JSON şemaları Pydantic modeli |
| OCR | PaddleOCR 3.x, `latin_PP-OCRv5_mobile_rec` | Aşağıdaki karşılaştırma |
| Dosya okuma | pypdfium2 (PDF: görüntü, metin ve yeri), python-docx (Word) | Metin içermeyen PDF sayfası OCR'a gider |
| Görüntü işleme | OpenCV | Düzleştirme, gölge temizleme, sayfayı parçalara ayırma |
| Veritabanı | SQLite | Tek sunucu, az kullanıcı; kurulum istemez |
| PDF | react-pdf, gömülü Liberation Sans | Özgün parçalar görüntü, yeni soru metni gerçek yazı olarak basılır |
| Çalıştırma | Docker Compose | |

## LLM seçimi (açık)
Kesinleşmedi; mimari buna bağlı değil. Yarışmanın ilk saatlerinde 2-3 aday aynı 20 soruluk setle denenir. Ölçütler sırayla: denetimden ilk seferde geçme oranı, Türkçe doğallığı, süre, hız sınırı, maliyet, gönderilen verinin eğitimde kullanılıp kullanılmadığı.
SRS'teki `gemma4:e2b` ve `Kumru-2B` yerel model adaylarıydı; API kararıyla ilk sürümden çıktı. Sunucuda model çalıştırma sonraki fazda aynı arayüze eklenebilir.

## OCR seçimi
**Seçim: PaddleOCR, ama `latin_PP-OCRv5_mobile_rec` modeliyle.** Eski sürüm kullanılmamalı: Fissio'daki PP-OCRv4 kurulumu `tr` dilini eski latin modeline yönlendiriyor ve ş, ğ, İ harflerini hiç üretemiyor.

PaddleOCR deposundaki karakter sözlükleri (19 Aralık 2026'da kontrol edildi):
| Karakter | Eski `latin_dict` | `ppocrv5_latin_dict` | `ppocrv6_dict` |
|---|---|---|---|
| ş Ş ğ Ğ İ | yok | var | var |
| ı ç ö ü | var | var | var |
| × ÷ ½ | yok | var | var |

| Seçenek | Değerlendirme |
|---|---|
| PP-OCRv5 latin | **Seçildi.** Türkçe resmî dil listesinde; Fissio'dan deneyim var |
| PP-OCRv6 | Yedek aday. Sözlüğü uygun; aynı 10 fotoğrafla v5'e karşı denenir |
| PaddleOCR-VL | Yükseltme adayı. OCRTurk'te genel birinci, ama daha ağır bir görü-dil modeli; laptopta hızı denenmeden seçilmez |
| Tesseract, EasyOCR, Surya | Türkçe için bu seçeneklerle doğrudan bir karşılaştırma bulamadık |

Seçimin dayanağı yukarıdaki sözlük karşılaştırması ve Fissio deneyimidir. OCRTurk (2026) karşılaştırmasında 7 model içinde genel olarak en iyi sonucu PaddleOCR-VL aldı; seçtiğimiz PP-OCRv5 o karşılaştırmada **yoktu**. Belgeler de makale, tez ve sunumdu. Fotoğraflanmış ilkokul kâğıdı **ölçülmedi**, kendi denememiz gerekir.
Kaynaklar: [PP-OCRv5 dilleri](https://www.paddleocr.ai/v3.7.0/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html) · [PaddleOCR sözlükleri](https://github.com/PaddlePaddle/PaddleOCR/tree/main/ppocr/utils/dict) · [OCRTurk](https://arxiv.org/abs/2602.03693)

Bilinen sınır: alt alta yazılmış kesir ve şekil güvenilir okunmaz. Bu yüzden öğretmenin metin onayı zorunludur (FR-13).

## API — `/api/v1`
İstek ve yanıt biçimleri: [Örnek JSON Çıktısı](11-ornek-json.md), bölüm 7-13.

| Yöntem | Yol | Açıklama |
|---|---|---|
| POST | /hesap/kayit, /hesap/giris, /hesap/cikis | Kimlik |
| GET | /hesap/ben | Giriş yapan öğretmen |
| GET/POST | /ogrenciler | Listele / ekle |
| GET/PATCH/DELETE | /ogrenciler/{id} | Detay / düzenle / sil (FR-06) |
| PUT | /ogrenciler/{id}/ayarlar | Uyarlama ayarları |
| POST/GET/DELETE | /ogrenciler/{id}/bep | BEP belgesi yükle / indir / sil |
| GET | /kagitlar | Öğretmenin kâğıt listesi |
| POST | /kagitlar | Dosya yükle; okunan sorular döner |
| PUT | /kagitlar/{id}/sorular | Düzeltilmiş metni onayla (FR-13) |
| GET | /kagitlar/{id}/sayfalar/{no} | Temizlenmiş özgün sayfa görüntüsü |
| POST | /kagitlar/{id}/uyarla | `ogrenci_idleri` ile uyarlamayı başlat |
| GET | /kagitlar/{id} | Durum ve sonuç ([Örnek JSON Çıktısı](11-ornek-json.md)) |
| PATCH | /uyarlanmis-sorular/{id} | Elle düzelt; yeniden denetlenir |
| POST | /uyarlanmis-sorular/{id}/yeniden-uret, /asli-kullan | Durdurulan soru için |
| POST | /uyarlanmis-kagitlar/{id}/onay | Öğretmen onayı |
| GET | /uyarlanmis-kagitlar/{id}/baski | Baskı verisi; onaylanmamışsa 409 (FR-41) |
| GET | /uyarlanmis-kagitlar/{id}/word | Word çıktısı (yalnızca Word kaynaklı kâğıtta) |
| POST | /uyarlanmis-kagitlar/{id}/cozum/oneri | İşaretlerden ayar önerisi |
| POST | /uyarlanmis-kagitlar/{id}/cozum/oneri/karar | Öneriyi kabul / reddet |
| GET | /giden-veri | Dışarı giden veri paneli (FR-61) |

## Repo klasörleri
| Klasör | İçerik | Kol |
|---|---|---|
| `backend/app/denetim`, `llm`, `uyarlama`, `oneri` | Denetim, LLM arayüzü, uyarlama hattı, ayar önerisi | A |
| `deneme/` | Soru seti, bozma seti, ölçüm betikleri | A |
| `web/` | Next.js arayüzü, özgün parçalardan PDF kurma | B |
| `backend/app/` kökü, `girdi`, `ogrenci`, `word` | İskelet, veritabanı, şemalar, hesap, OCR ve sayfa parçaları, öğrenci kaydı, Word düzenleme | C |
| `backend/app/routers/` | Her dosya tek kolun; `main.py` klasörü kendisi tarar | A ve C |

## Tarayıcı arka uca nasıl ulaşır
Tarayıcı yalnızca web sunucusunun `/api/v1` yoluna gider; web sunucusu isteği `BACKEND_ADRES` değişkenindeki arka uca iletir (yerelde `http://localhost:8000`, Docker'da `http://backend:8000`). Böylece telefon, laptopun adresini açtığında başka ayar gerekmez, CORS ve çerez sorunu çıkmaz.

## Kurulum yeri
- **Yarışma:** laptopta Docker Compose. Telefon aynı ağdan bağlanır; salon ağı cihazları ayırıyorsa laptop veya telefon erişim noktası açılır.
- **Sonra:** okuldaki bir bilgisayar. Kayıtlar okuldan çıkmaz, yalnızca soru metni dış API'ye gider.
