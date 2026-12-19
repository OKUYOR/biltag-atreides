# Çözülmüş Kâğıttan Öneri

**Amaç:** Çocuğun boş bıraktığı sorulara bakıp bir sonraki kâğıt için ayar önermek. Gereksinimler: FR-50 … FR-53. Süre yetmezse **ilk kesilecek** modüldür.

## Akış
1. Öğretmen uyarlanmış kâğıdı seçer, çözülmüş hâlinin fotoğrafını yükler.
2. Köşe işaretleriyle kâğıt düzeltilir; işlem kutularının yeri `ortak/kagit-duzeni.json` dosyasından bilinir. Tam sayfa yer kaplayan soru `belirsiz` döner.
3. Her kutudaki koyu piksel oranına göre `bos`, `dolu` veya `belirsiz` denir (OpenCV). El yazısı **okunmaz**.
4. Fotoğraf silinir.
5. Öğretmen düzeltir, doğru/yanlışı işaretler.
6. Kurallar ayar önerir; öğretmen kabul ederse ayar değişir. İşaretler silinir.

## Öneri kuralları (başlangıç, pedagojik dayanağı yok)
| Durum | Öneri |
|---|---|
| Boş kalan soruların en az yarısında, en uzun cümle sınıra en çok 2 kelime uzakta | `max_kelime` 2 azalır (en az 6) |
| Bütün sorular dolu ve doğru | Değişiklik önerilmez |
| Dolu ama yanlış çoğunlukta | Ayar önerilmez: "Sorun okumada olmayabilir" |
| 3'ten az soru var | "Öneri için yeterli soru yok" |

Boş kâğıdın nedeni okuma güçlüğü olmayabilir. Sistem neden **söylemez**, yalnızca öneri verir; teşhis yapmaz.

## Sınırlar
- Geçmiş, grafik ve karşılaştırma yoktur (öğrenci takibi kapsam dışı).
- Fotoğrafta ad ve el yazısı bulunur; dış API'ye gitmez.

## Test
Boş, dolu, silinmiş, hafif kurşun kalem ve eğik fotoğraf örnekleri; kural tablosunun her satırı.
