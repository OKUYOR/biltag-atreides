# Yol Haritası

**Yarışma: 19-20 Aralık 2026, 36 saat, 3 kişi.** İş, [GitHub issue'ları](https://github.com/OKUYOR/biltag-atreides/issues) üzerinden yürür: 6 tur, her turda kişi başına 1 issue, toplam 18. Saatler yarışmanın başlangıcına göredir (S+0) ve plandır, ölçüm değildir.

## Nasıl ilerlenir
1. Kendi kolundaki **en küçük numaralı açık issue'yu** al.
2. "Önce bitmesi gereken" bölümündeki issue'lar birleşmiş mi bak. Birleşmediyse o kişiye haber ver.
3. `git switch main` ve `git pull` yap, agent'ı repo klasöründe aç.
4. Issue'nun sonundaki "Agent'a verilecek metin" kutusunu agent'a yapıştır.
5. Agent PR açınca değişikliği oku, **bitti ölçütündeki komutları kendin çalıştır**, "sen yap" maddelerini yap.
6. PR'ı birleştir. Issue kendiliğinden kapanır. 1. adıma dön.

Tur bir kapı değildir: beklediğin issue'lar bittiyse, diğerleri geride olsa da sonraki issue'na geç.

## Sıra
| Tur | Plan | A: selimdmrc0 | B: Mustafayildiiz | C: 10sinan |
|---|---|---|---|---|
| Tur 1: Temel | S+0 → S+3 | [#1](https://github.com/OKUYOR/biltag-atreides/issues/1) Denetim fonksiyonları ve soru seti (bekler: yok) | [#2](https://github.com/OKUYOR/biltag-atreides/issues/2) Web iskeleti ve özgün kâğıt üzerinde düzenleme (PDF) (bekler: yok) | [#3](https://github.com/OKUYOR/biltag-atreides/issues/3) Arka uç iskeleti, veritabanı ve giriş (bekler: yok) |
| Tur 2: Parçalar | S+3 → S+7 | [#4](https://github.com/OKUYOR/biltag-atreides/issues/4) LLM arayüzü, cümle bölme ve işlem çıkarma (bekler: #1, #3) | [#5](https://github.com/OKUYOR/biltag-atreides/issues/5) Karşılaştırma ve okunan metin ekranları (bekler: #2) | [#6](https://github.com/OKUYOR/biltag-atreides/issues/6) Fotoğraf ve PDF'ten soru ve sayfa parçaları çıkarma (bekler: #3) |
| Tur 3: Hat | S+7 → S+12 | [#7](https://github.com/OKUYOR/biltag-atreides/issues/7) Uyarlama hattı ve uçları (çoklu öğrenci) (bekler: #4) | [#8](https://github.com/OKUYOR/biltag-atreides/issues/8) Giriş, ana sayfa, öğrenci ve yazdırma ekranları (bekler: #5) | [#9](https://github.com/OKUYOR/biltag-atreides/issues/9) Öğrenci kaydı, ayarlar ve BEP belgesi (bekler: #6) |
| Tur 4: Birleştirme | S+12 → S+20 | [#10](https://github.com/OKUYOR/biltag-atreides/issues/10) Bozma seti ölçümü, prompt iyileştirme ve demo kaydı (bekler: #7) | [#11](https://github.com/OKUYOR/biltag-atreides/issues/11) Gerçek API'ye bağlama ve uçtan uca ceviz sorusu (bekler: #7, #8, #9) | [#12](https://github.com/OKUYOR/biltag-atreides/issues/12) Gizlilik testleri ve tek komutla kurulum (bekler: #7, #9) |
| Tur 5: Ek özellik | S+20 → S+30 | [#13](https://github.com/OKUYOR/biltag-atreides/issues/13) Ayar önerisi kuralları ve YZ uyarı notu (bekler: #10) | [#14](https://github.com/OKUYOR/biltag-atreides/issues/14) Soru işaretleme ve ayar önerisi ekranı (bekler: #11) | [#15](https://github.com/OKUYOR/biltag-atreides/issues/15) Word dosyasını yerinde düzenleme (bekler: #12) |
| Tur 6: Sunum | S+30 → S+36 | [#16](https://github.com/OKUYOR/biltag-atreides/issues/16) Son ölçüm ve jüri soruları (bekler: #10) | [#17](https://github.com/OKUYOR/biltag-atreides/issues/17) Arayüz cilası ve demo kâğıtları (bekler: #11) | [#18](https://github.com/OKUYOR/biltag-atreides/issues/18) README, demo provası ve yedek plan (bekler: #10, #12) |

## Kritik yol
#3 → #4 → #7 → #11. Arka uç iskeleti (#3) gecikirse herkes gecikir; ilk o birleşir. B kolu ilk üç turda sahte veriyle çalıştığı için kimseyi beklemez.

## Eşikler
- **S+3:** #3 birleşti.
- **S+7:** LLM sağlayıcısı seçildi (#4).
- **S+16:** ceviz sorusu fotoğraftan PDF'e uçtan uca gidiyor (#11). Gitmiyorsa Tur 5 iptal, herkes #11'e yardım eder.
- **S+30:** özellik ekleme biter, yalnızca hata düzeltilir.
- Tur 4 ve 5 arasında sırayla uyku: herkese en az 5 saat.

## Çakışmayı önleyen kurallar
- Her kol yalnızca kendi klasörlerine dokunur ([Teknik Mimari](03-teknik-mimari.md)).
- Ortak biçim `backend/app/semalar.py` dosyasıdır, sahibi C koludur. Değişiklik gerekirse C'ye issue açılır.
- Başka kolun hatasını düzeltme; o kola `bug` etiketli issue aç. Hatalar sıradaki issue'dan önce gelir.
- Yarışma boyunca belgelerin geçerli sürümü repodaki `docs/` klasörüdür.

## Süre yetmezse kesme sırası
1. Tur 5'in tamamı (#13 ve #14: ayar önerisi ve YZ uyarı notu; #15: Word). Word kesilirse öğretmen dosyayı PDF olarak kaydedip yükler
2. Renkli hece ve OpenDyslexic (#8'in son maddesi)
3. BEP belgesi ekleme (#9; form kalır)
4. Taranmış PDF (#6)

**Tur 5 kesilirse** #13, #14 ve #15'i GitHub'da "not planned" olarak kapatın. Açık kalırlarsa "en küçük numaralı açık issue" kuralı herkesi onlara götürür. Kapatınca sıradaki iş Tur 6'dır (#16, #17, #18); bu issue'lar Tur 5'i beklemez.

**Kesilmez:** fotoğraftan okuma, denetim, yan yana onay, öğretmenin kâğıdının korunması.

## Yarışmadan sonra
- [ ] Özel eğitim öğretmeniyle kâğıt ve ayar eşiklerini gözden geçir
- [ ] Okul bilgisayarına kurulum, HTTPS, KVKK belgeleri
- [ ] Otizm profili, hafif zihinsel yetersizlik profili
- [ ] Fen ve sosyal bilgiler (cevabı hesaplanamayan sorular için yeni denetim gerekir)
- [ ] MP3 seslendirme, kazanımdan üretim, sunucuda yerel model
