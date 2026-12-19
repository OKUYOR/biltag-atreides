# Çözülmüş Kâğıttan Öneri

**Amaç:** Çocuğun boş bıraktığı sorulara bakıp bir sonraki kâğıt için ayar önermek. Gereksinimler: FR-50 … FR-53. Süre yetmezse **ilk kesilecek** modüllerdendir.

## Akış
1. Öğretmen uyarlanmış kâğıdı seçer.
2. Elindeki çözülmüş kâğıda bakıp her soruyu doğru, yanlış veya boş diye işaretler. Fotoğraf **yüklenmez**.
3. Kurallar ayar önerir; öğretmen kabul ederse ayar değişir. İşaretler silinir.

Fotoğraftan otomatik boş/dolu algılama yoktur: kâğıt öğretmenin kendi kâğıdı olduğu için işlem alanlarının yeri bilinmez.

## Öneri kuralları (başlangıç, pedagojik dayanağı yok)
| Durum | Öneri |
|---|---|
| Boş kalan soruların en az yarısında, en uzun cümle sınıra en çok 2 kelime uzakta | `max_kelime` 2 azalır (en az 6) |
| Bütün sorular doğru | Değişiklik önerilmez |
| Yanlışlar çoğunlukta | Ayar önerilmez: "Sorun okumada olmayabilir" |
| 3'ten az soru var | "Öneri için yeterli soru yok" |

Boş sorunun nedeni okuma güçlüğü olmayabilir. Sistem neden **söylemez**, yalnızca öneri verir; teşhis yapmaz.

## Sınırlar
Geçmiş, grafik ve karşılaştırma yoktur (öğrenci takibi kapsam dışı).

## Test
Kural tablosunun her satırı, eksik işaretle istek, karar sonrası işaretlerin silinmesi.
