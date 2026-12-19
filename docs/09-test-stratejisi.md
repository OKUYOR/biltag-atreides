# Test Stratejisi

## Denetim birim testleri (önce bunlar yazılır)
| Durum | Beklenen |
|---|---|
| "verdi" → "verdi", `48-15` / `48-15` | Geçer (33 = 33) |
| "verdi" → "aldı", `48-15` / `48+15` | Durur (33 ≠ 63), sayı kontrolü geçse bile |
| 15 → 51 | Sayı kontrolünde durur |
| Metne yeni sayı eklendi | Sayı kontrolünde durur |
| `48-(10+5)` / `48-10-5` | Geçer, aynı işlem |
| `2+2` / `2*2` | Durur; cevap aynı (4) ama işlem farklı |
| "en az" silindi | Koşul kontrolünde durur |
| "en fazla" → "en çok" | Geçer, eş anlamlı |
| Şık silindi veya sırası değişti | Durur |
| İşlem çıkarılamadı (`cozulebilir: false`) | Durur: "denetlenemedi" |
| İfadede izin verilmeyen öğe (fonksiyon, isim) | Reddedilir, çalıştırılmaz |

## Bozma seti
20 soru, her biri için 1 doğru ve 1 bilerek bozulmuş uyarlama (yön, sayı, koşul, hedef değişimi). İki sayı raporlanır:
- **Yakalama oranı:** bozuklardan kaçı durdu
- **Boşuna durdurma oranı:** doğrulardan kaçı durdu

Sunumda yalnızca ölçülen sayı söylenir.

## Gizlilik testleri
- Sahte LLM sağlayıcısına giden gövdede test öğrencisinin adı, sınıfı ve BEP metni **aranır, bulunmamalı**.
- 24 saati dolan özgün dosya ve sayfa görüntüleri diskten siliniyor; metinler kalıyor.
- Başka öğretmenin öğrencisi, kâğıdı ve BEP dosyası → 404.
- Öğrenci silinince BEP dosyası diskten de siliniyor.

## Kâğıdı koruma testleri
- Özgün sayfadaki her koyu iz bir parçanın içinde kalıyor; hiçbir içerik kaybolmuyor.
- Değişmeyen parçalar çıktıda özgünle aynı görüntü.
- Yeni metin uzayınca alttaki parçalar kayıyor, yandaki resim yerinde kalıyor, hiçbir parça üst üste binmiyor.
- İki sütunlu kâğıtta bir sütun uzayınca diğeri kıpırdamıyor.

## OCR denemesi
10 gerçek ve birbirinden farklı kâğıt (tek ve iki sütunlu, resimli, tablolu; düz, eğik, gölgeli, eski fotokopi). Ölçülen: sayı hatası, ş/ğ/İ hatası, sayfa süresi. PP-OCRv5 ve v6 aynı setle karşılaştırılır.

## Elle
- Özgün kâğıt ile uyarlanmış kâğıt 2 metreden ayırt edilebiliyor mu?
- Bir öğretmen aynı kâğıdı elle ve sistemle hazırlar; süre yazılır (25 dk > 3 dk tahmininin sınanması).
- Demo senaryosu ([UI-UX Rehberi](05-ui-ux-rehberi.md)) en az 3 kez baştan sona çalıştırılır.
