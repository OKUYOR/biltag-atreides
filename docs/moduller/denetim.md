# Denetim

**Amaç:** Uyarlanmış sorunun asıl soruyla aynı soru olduğunu denetlemek. Projenin asıl farkı. Gereksinimler: FR-30 … FR-37.

## Kontroller
| Kontrol | Nasıl | Farklıysa |
|---|---|---|
| Sayılar | Asıldaki her sayı en az aynı kez geçer, yeni sayı eklenmez | Durur |
| İşlem | İki ifade, sayıların yerine rastgele sayılar konup birkaç kez hesaplanır; sonuçlar hep aynıysa işlem aynıdır | Durur |
| Cevap | İki ifadeyi kod hesaplar | Durur |
| Olumsuzluk ve koşul | Eş anlamlı gruplar: değil · hariç · yalnızca/sadece · en az · en çok/en fazla | Durur |
| Şıklar | Birebir aynı liste | Durur |
| Cümle uzunluğu | En uzun cümle ≤ `max_kelime` | Yeniden üretir, düzelmezse uyarır |
| YZ uyarı notu | Ayrı çağrı iki metni okur, anlam kayması görürse yazar | Yalnızca uyarır |

İşlem kontrolü neden böyle: `48-(10+5)` ile `48-10-5` aynı işlemdir, geçmeli. `2+2` ile `2*2` aynı cevabı (4) verir ama farklı sorudur, durmalı.

## Hangi hatayı hangi kontrol yakalar
| Hata | Yakalayan |
|---|---|
| 15 → 51 | Sayılar |
| "verdi" → "aldı" | İşlem ve cevap. **Sayı kontrolü yakalamaz** |
| "en az" silindi | Koşul |
| "kaç kaldı" → "kaç verdi" | İşlem, model hedefi doğru çıkardıysa |

## Akış
Asıl metnin işlemi (soru başına bir kez) + yeni metnin işlemi (ayrı çağrı) → kod kontrolleri → `gecti` veya gerekçeli `durduruldu`.
Durdurulan soruda öğretmen: düzeltir (yeniden denetlenir), yeniden üretir veya asıl soruyu kullanır. Kararı zorla geçiremez.

## Yakalayamadıkları
- OCR'ın iki metne birden taşıdığı yanlış sayı → öğretmenin metin onayı.
- Modelin iki metinde aynı biçimde yaptığı işlem hatası → öğretmenin son onayı.
- `-ma/-me`, `-maz/-mez`, `-sız` ekleriyle kurulan olumsuzluk: kelime listesi görmez; işlem kontrolüne ve uyarı notuna kalır.
- Yazıyla sayı ("iki katı", "yarısı", "düzine"): sayı kontrolü rakama bakar. Uyarlamada kelime aynen korunmalıdır.
- Cevabı tek bir işlemle bulunmayan soru (çizim, sıralama, karşılaştırma): "denetlenemedi" diye durur, asıl soru kullanılır.

## Test
[Test Stratejisi](../09-test-stratejisi.md) birim tablosu ve bozma seti.
