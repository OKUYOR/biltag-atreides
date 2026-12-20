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

## Cevabı görsele bağlı soru (#58)
Soru bir görsele gönderme yapıyorsa ("grafik", "şekil", "tablo", "sayı doğrusu", "aşağıdaki"…) ya da öncül içeriyorsa (I, II, III), cevap metinden hesaplanamaz (`girdi.sorular.cevap_hesaplanamaz_mi`). Bu soruda:
- İşlem çıkarma çağrısı gitmez; işlem ve cevap karşılaştırılmaz (`hesaplanmadi: true`, "doğru" denmez).
- Onun yerine **gönderme** kontrolü: asıldaki her gönderme sözü (grafik, şekil, tablo, çizelge, resim, görsel, sayı doğrusu, saat) yenide de geçer; yalnızca yön sözü varsa ("aşağıda verilen") yenide herhangi bir gönderme kalması yeter. Öncüller eksiksiz, aynı sırada ve kelimesi kelimesine aynı içerikte olur (büyük-küçük harf ve noktalama sayılmaz). Tutmazsa durur: "Asıl metinde "grafik" geçiyor, yenisinde yok."
- Sayı, olumsuzluk/koşul ve şık kontrolleri aynen çalışır. Geçerse gerekçe: "Cevap görsele bağlı, hesaplanmadı; metin denetlendi."
- Grafik okunmaz, görsel dışarı gitmez.
- Alt soru ("1-b)") da görsele bağlı sayılır: üst sorusu bir görseli adlandırıyorsa (yalnız "aşağıdaki" ya da "saat" yetmez) ve alt soru metninde rakam yoksa (#81).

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
- Cevabı tek bir işlemle bulunmayan, görsele de gönderme yapmayan soru (sıralama, karşılaştırma): "denetlenemedi" diye durur, asıl soru kullanılır.
- Görsele bağlı soruda sözler korunup anlam değişirse (ör. "en çok satılan" → "en çok üretilen") gönderme kontrolü görmez; uyarı notuna ve öğretmenin onayına kalır.

## Test
[Test Stratejisi](../09-test-stratejisi.md) birim tablosu ve bozma seti.
