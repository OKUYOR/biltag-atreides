# Kâğıt Çıktısı

**Amaç:** Sınıf kâğıdını ve öğrenci kâğıtlarını uzaktan ayırt edilemeyen aynı düzende basmak. Gereksinimler: FR-40 … FR-43.

## Görünüm kuralları
İngiliz Disleksi Derneği rehberi temel alınır.
- A4, Arial veya Verdana, 14 punto, 1,5 satır aralığı, sola yaslı, her satırda tek bilgi.
- Her sorunun altında aynı boyda işlem kutusu.
- İki kâğıtta başlık, soru sayısı, soru sırası, kutu yerleri ve sayfa sayısı aynıdır.
- Tek fark köşedeki küçük işaret: sınıfınki ○, uyarlanmış □ ve sıra numarası. Öğrenci adı **basılmaz**, öğrenci kendisi yazar.
- Dört köşede iki kâğıtta da bulunan küçük hizalama işareti ([Çözülmüş Kâğıttan Öneri](cozulmus-kagittan-oneri.md) için).

Sınıf kâğıdının **metni asıl hâliyle** kalır, yalnızca düzeni yenilenir.

## Sabit yerleşim
Her sayfada 3 eşit soru yuvası vardır: üstte metin alanı, altta işlem kutusu. Yuva, kutu ve köşe işareti ölçüleri `ortak/kagit-duzeni.json` dosyasında milimetre olarak durur. PDF bu dosyaya göre çizilir, boş/dolu algılama kutuyu aynı dosyadan bulur.
Bir sorunun herhangi bir hâli yuvaya sığmazsa o soru **bütün kâğıtlarda** tam sayfa yer kaplar.

## Aynılığı bozan durumlar
Renkli hece, OpenDyslexic, 16 punto veya farklı yazı tipi seçilirse uyarı gösterilir. Kısa cümleler daha çok satır tutabilir; sabit yuva bu farkı gizler.

## Kural
Durdurulmuş veya onaysız soru varken PDF düğmesi kapalıdır; kontrol sunucudadır.

## Test
ş ğ İ ı × ÷ harfleri, sayfa sayısı eşitliği, 2 metreden ayırt etme denemesi, siyah beyaz yazıcı.
