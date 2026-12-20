# BEP-Köprü

Öğretmen boş soru kâğıdının fotoğrafını çeker; sistem disleksili öğrencinin okuyabileceği hâlini hazırlar ve **sorunun bozulmadığını denetler**.

BİLTAG Hackathon 2026, Eğitim Eşitliğinde Yapay Zekâ · Engelsiz Erişim > Erişilebilir Öğrenme

## Sorun
Disleksili çocuk matematiği bilebilir ama uzun soruyu okuyamaz, boş bırakır ve "matematiği zayıf" sanılır. Öğretmenin her ders için ona ayrı kâğıt hazırlamaya vakti yetmeyebilir. Bir yapay zekâ sohbet aracı soruyu sadeleştirir, ama sadeleşen sorunun hâlâ aynı soru olup olmadığını denetlemek öğretmene kalır.

## Çözüm
1. Öğretmen elindeki herhangi bir boş matematik kâğıdının fotoğrafını telefonla çeker ya da PDF/Word yükler.
2. Kâğıt sunucuda okunur (OCR); öğretmen okunan metni onaylar.
3. Her öğrenci için, kendi ayarına göre (en fazla kaç kelimelik cümle, yazı tipi, punto) soru metni kısa cümlelere bölünür.
4. **Denetim:** model iki metnin işlemini ayrı ayrı yazar; sayıları, işlemi, cevabı, olumsuzluk ve koşul kelimelerini ve şıkları **kod** karşılaştırır. Fark varsa soru durur ve zorla geçirilemez.
5. Öğretmen eski ve yeni hâli yan yana görür, onaylar.
6. Çıkan kâğıt öğretmenin **kendi kâğıdıdır**: başlık, resim ve düzen yerinde durur, yalnızca soru metni değişir. Amaç, uzaktan sınıfın kâğıdından ayırt edilmemesi.

Örnek: "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?" → "Ali'nin 48 cevizi var. 15 cevizi kardeşine verdi. Kaç cevizi kaldı?" Cevap ikisinde de 33. "Verdi" yerine "aldı" yazılırsa cevap 63 olur ve soru durur.

## Görünüm
Demo kâğıdı ve iki öğrenci için çıkan kâğıtlar: [özgün](docs/demo/ozgun-kagit.pdf) · [Öğrenci A](docs/demo/uyarlanmis-a.pdf) · [Öğrenci B](docs/demo/uyarlanmis-b.pdf).

## Ölçülen sayılar
Ayrıntı ve nasıl okunacağı: [Ölçüm](docs/olcum.md), [Karar Kaydı](docs/12-karar-kaydi.md) K20.

| Ölçü | EVREN `qwen3.8-flash-next` | Gemini `gemini-3.5-flash-lite` |
|---|---|---|
| Bozulmuş 20 sorudan yakalanan | 19/20 | 19/20 ilk ölçüm; 20/20 prompt aynı sete bakılarak düzeltildikten sonra |
| Doğru 20 uyarlamadan boşuna durdurulan | 0/20 | 0/20 |
| 6 soruluk sayfa, 1 öğrenci | 38 sn | 61 sn (48 sn'si hız sınırı beklemesi) |
| Demo kâğıdı, 3 soru × 2 öğrenci (Docker) | 26–28 sn (iki koşu) | ölçülmedi |

Bozma seti sayıları tek koşudur; uyarlamalar elle yazılmış 20 soru çiftidir. "Hatasız" demiyoruz: model iki metinde aynı hatayı yaparsa veya OCR bir sayıyı yanlış okursa denetim bunu görmez. Son karar öğretmenindir.

## Kurulum
Gerekenler: Docker (Compose dahil).
```
git clone https://github.com/OKUYOR/biltag-atreides.git
cd biltag-atreides
cp .env.example .env      # BEP_SIFRE_ANAHTARI ve LLM_* değerlerini doldurun
docker compose up --build
```
Tarayıcıda http://localhost:3000. Telefondan aynı ağda `http://<bilgisayarın IP adresi>:3000`. İlk derleme OCR modellerini indirir; sonra internet yalnızca uyarlama için gerekir. Değişkenler, EVREN anahtarı, telefondan bağlanma ve sorun giderme: [Kurulum](docs/kurulum.md). Demo verisi ve 3 dakikalık akış: [Demo Akışı](docs/demo-akisi.md).

## Mimari
```
Telefon / tarayıcı (Next.js)
        │  aynı adres üzerinden /api/v1
        ▼
FastAPI ── PaddleOCR (sunucuda)       fotoğraf, PDF, Word → sorular ve sayfadaki yerleri
   │   ── SQLite + şifreli BEP dosyaları
   │   ── denetim (kod)               sayılar, işlem, cevap, olumsuzluk/koşul, şıklar
   ▼
Dış LLM API (OpenAI uyumlu, şu an EVREN)   yalnızca onaylı soru metni + kelime sınırı
```
Model cümleleri ve işlem ifadesini yazar; cevabı hesaplamaz, karar vermez. Asıl ve yeni metin ayrı çağrılarda çözümlenir. Sağlayıcı değiştirmek yalnızca ayardır. Ayrıntı: [Teknik Mimari](docs/03-teknik-mimari.md).

## Gizlilik
- Dışarıya (LLM API'sine) yalnızca öğretmenin onayladığı soru metni ve en fazla kelime sayısı gider. Öğrenci adı, sınıfı, BEP belgesi ve fotoğraf gitmez. Giden her çağrı "Dışarı giden veri" panelinde aynen görünür.
- OCR, öğrenci kayıtları ve şifreli BEP belgeleri sunucuda kalır. Yüklenen özgün dosya en çok 24 saat sonra silinir. Tanı sorulmaz, saklanmaz.
- Repoda ve demoda yalnızca uydurma öğrenci ve uydurma BEP belgesi vardır.
- "Hiçbir veri dışarı çıkmıyor" demiyoruz: soru metni dışarı gider. Gerçek okulda HTTPS, veli rızası ve aydınlatma metni gerekir. Ayrıntı: [Kimlik ve Yetki](docs/06-kimlik-ve-yetki.md).

## Sınırlar
- 3-4. sınıf matematik problemleri ve disleksi için okuma desteği. Diğer dersler ve profiller sonraki sürümde.
- Tek işlemle çözülmeyen soru "denetlenemedi" diye durur; öğretmen asıl soruyu kullanır. Cevabı grafik, şekil veya öncülden çıkan sorunun denetimi henüz tamamlanmadı.
- "-ma/-me", "-sız" ile kurulan olumsuzluğu ve yazıyla yazılmış sayıları ("iki katı", "yarısı") denetim görmez.
- Kâğıt hazırlama süresinin kısaldığı ölçülmedi.
- Yarışma ağında bağlantı HTTP'dir.

## Ekip çalışması
Her iş bir GitHub issue'sudur. Kendi kolundaki en küçük numaralı açık issue alınır, sonundaki "Agent'a verilecek metin" agent'a verilir, PR'ı kişi kendisi okuyup bitti ölçütünü çalıştırarak birleştirir. Sıra: [Yol Haritası](docs/10-yol-haritasi.md) · Belgeler: [docs/](docs/README.md) · Agent kuralları: [AGENTS.md](AGENTS.md)
