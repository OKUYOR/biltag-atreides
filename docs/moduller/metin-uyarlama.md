# Metin Uyarlama

**Amaç:** Soruyu, anlamı ve zorluğu değişmeden, öğrencinin ayarına uyan kısa cümlelere bölmek. Gereksinimler: FR-20 … FR-22.

## Modele verilen kurallar
- Her cümlede tek bilgi; özne başta, fiil sonda.
- Cümle en fazla `max_kelime` kelime.
- Sayılar rakamla ve aynen kalır. Özel adlar değişmez.
- Olumsuzluk ve koşul kelimeleri (değil, hariç, yalnızca, en az, en fazla) korunur.
- Şıklara dokunulmaz. İpucu, açıklama, çözüm veya yeni bilgi eklenmez.
- Çıktı yalnızca `cumleler` listesidir.

## Akış
Öğrenci × soru → istek ([Örnek JSON Çıktısı](../11-ornek-json.md) 1. bölüm) → Pydantic doğrulaması → [Denetim](denetim.md) → başarısızsa gerekçeyle birlikte en çok 2 yeniden üretim.

## Çoklu öğrenci
Her öğrencinin metni ayrı üretilir. Ayarları aynı olan iki öğrenciye farklı ama ikisi de denetimden geçmiş metin çıkabilir (bilinçli karar, K10).

## Sınırlar
- İstek gövdesinde öğrenciye ait hiçbir alan bulunmaz.
- Model cevap, puan veya "doğru" bilgisi döndürmez.

## Hata
Zaman aşımı veya geçersiz yanıt bir deneme sayılır. Deneme bitince soru "üretilemedi" gerekçesiyle durur.

## Test
Sahte sağlayıcıyla: geçerli yanıt, bozuk JSON, zaman aşımı, gövdede öğrenci adı araması.
