# Agent kuralları

BEP-Köprü: öğretmenin elindeki herhangi bir boş matematik kâğıdını, düzenini koruyarak disleksili öğrenci için kısa cümlelere çeviren ve **sorunun bozulmadığını denetleyen** web uygulaması. Yarışma projesi, 36 saat, 3 kişi. Belgeler `docs/` altında, dil Türkçe.

## Çalışma biçimi
- Her iş bir GitHub issue'sudur. Yalnızca verilen issue'yu yap.
- Güncel `main`'den dal aç, küçük commit'ler at (`feat:`, `fix:`, `docs:`, `test:`), `Closes #N` içeren PR aç. `main`'e doğrudan gönderme, PR'ı kendin birleştirme.
- Commit ve PR metinlerine yapay zekâ imzası, "Generated with" satırı veya ortak yazar ekleme. Yazar, kişinin kendi git kimliğidir.
- Belge eksikse veya çelişiyorsa varsayım yapma, sor. Çelişkide `docs/12-karar-kaydi.md` geçerlidir.
- Bitti ölçütündeki komutları gerçekten çalıştır. Geçmeyen testi gevşetme veya silme, sonucu olduğu gibi bildir.

## Klasör sahipliği
| Kol | Sahibi | Dokunabileceği yerler |
|---|---|---|
| A | selimdmrc0 | `backend/app/denetim`, `llm`, `uyarlama`, `oneri`, `routers/uyarlama.py`, `routers/oneri.py`, bunların testleri, `deneme/` |
| B | Mustafayildiiz | `web/` |
| C | 10sinan | `backend/app/` kökü, `girdi`, `ogrenci`, `word`, diğer router'lar, bunların testleri, kök dosyalar, `deneme/ocr`, `deneme/ornek_veri.py` |

Issue'daki "Yalnızca bu dosyalara dokun" listesi bu tablodan önce gelir. Başka kolun dosyasında hata bulursan düzeltme, kişiye söyle: o kola `bug` etiketli issue açılır.

## Değişmez kurallar
1. Dış LLM API'sine yalnızca onaylı soru metni ve sayısal ayar gider. Öğrenci adı, sınıfı, BEP belgesi ve fotoğraf **asla** gitmez.
2. Cevabı ve kararı model değil **kod** verir. Asıl ve yeni metin aynı istekte modele verilmez (tek istisna: kâğıdı durdurmayan uyarı notu).
3. Durdurulan soru zorla geçirilemez.
4. Öğretmenin kendi kâğıdı korunur: yalnızca soru metni değişir, tanınmayan her şey özgün kalır. Kendi kâğıt şablonumuz yoktur.
5. Özgün dosya sunucuda en çok 24 saat durur. Tanı sorulmaz, saklanmaz, ekranda yazmaz.
6. `eval` ve `exec` yok. Anahtar ve parola koda, teste veya loga yazılmaz.
7. Repoda gerçek öğrenci bilgisi ve ders kitabı sayfası bulunmaz.

Ayrıntı: `docs/08-kodlama-standartlari.md`. Veri biçimi: `docs/11-ornek-json.md`.

## Komutlar
- Arka uç: `cd backend && pip install -e . && python -m pytest`
- Arayüz: `cd web && npm install && npm run dev`, kontrol için `npm run build && npm test`
- Hepsi: `docker compose up`
