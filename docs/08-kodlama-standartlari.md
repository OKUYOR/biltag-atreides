# Kodlama Standartları

Bu doküman **her prompt'a eklenir**.

## Genel
- Önce doküman, sonra kod. Kodla çelişen doküman aynı gün güncellenir.
- Küçük, tek amaçlı commit'ler: `feat:`, `fix:`, `docs:`.
- Sırlar koda gömülmez; `.env` repoya girmez, `.env.example` girer.
- Alan adları Türkçe ve ASCII (`uyarlanmis_kagitlar`, `max_kelime`); JSON, veritabanı ve kodda aynı.

## Python (arka uç)
- Katmanlar: `router → servis → depo`. Router'da iş kuralı yok.
- Denetim **saf fonksiyonlardır**: ağ, veritabanı veya LLM çağırmaz; tek başına test edilir.
- İşlem ifadesi `eval` ile **çalıştırılmaz**. `ast` ile ayrıştırılır; yalnızca sayı, `+ - * /` ve parantez kabul edilir.
- Hesap `Fraction` ile yapılır; `float` karşılaştırması yok.
- Küçük harfe çevirme Türkçeye göre yapılır: önce `İ→i`, `I→ı`, sonra `lower()`.
- LLM yanıtı Pydantic ile doğrulanır; uymayan yanıt başarısız deneme sayılır.
- LLM yalnızca `LlmSaglayici` arayüzünden çağrılır. İsteği kuran fonksiyon öğrenci nesnesi almaz, yalnızca metin ve ayar alır.
- Öğrenci adı, BEP içeriği, parola ve anahtar loglanmaz.

## Arayüz (Next.js)
- Denetim kararı arayüzde hesaplanmaz; sunucudan gelen `durum` gösterilir.
- Her asenkron ekranda yükleniyor, hata ve boş durumu bulunur.

## Test
Bkz. [Test Stratejisi](09-test-stratejisi.md). YZ üretimli kod birleşmeden önce okunur ve çalıştırılır.
