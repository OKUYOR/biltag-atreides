# Kurulum

Gerekenler: [Docker](https://docs.docker.com/get-docker/) (Compose dahil) ve internet (yalnızca ilk kurulumda).

## Tek komutla kurulum
```
git clone https://github.com/OKUYOR/biltag-atreides.git
cd biltag-atreides
cp .env.example .env
```
`.env` dosyasını açıp doldurun (aşağıdaki tablo). Sonra:
```
docker compose up --build
```
İlk derleme birkaç GB indirir ve birkaç dakika sürer (PaddleOCR ve OCR modelleri imaja kurulurken girer). Sonraki açılışlar saniyeler sürer ve internet gerektirmez. Hazır olunca tarayıcıda **http://localhost:3000** açılır.

| Değişken | Ne | Not |
|---|---|---|
| `BEP_SIFRE_ANAHTARI` | BEP belgelerini diskte şifreleyen anahtar | **Zorunlu.** Boşsa BEP yüklenemez. Üretmek için `openssl rand -base64 32`. Kaybolursa yüklenmiş belgeler açılamaz; kimseyle paylaşmayın ve repoya koymayın |
| `LLM_SAGLAYICI`, `LLM_TABAN_ADRES`, `LLM_MODEL`, `LLM_ANAHTAR` | Uyarlama için LLM API'si (OpenAI uyumlu). Varsayılan EVREN, aşağıya bakın | Boşsa uyarlama "Yapay zekâ hizmetine ulaşılamadı" der; giriş, öğrenci kaydı ve kâğıt yükleme çalışır |
| `OZGUN_SAAT` | Yüklenen özgün dosyanın sunucuda durduğu süre | Boşsa 24; en çok 24 |
| `UYARLAMA_ES_ZAMANLI` | Aynı anda giden en çok LLM çağrısı | Boşsa 4. API hız sınırına takılırsanız düşürün |
| `ORNEK_PAROLA` | Demo sıfırlamada eklenen uydurma öğretmenin (`ogretmen@ornek.test`) parolası | Boşsa her sıfırlamada rastgele üretilip bir kez ekrana yazılır |
| `LLM_KAYIT_DOSYASI` | İnternetsiz demo için yanıtların kaydedildiği dosya | Docker'da `/veri/llm_kayit.json`. Bkz. [Demo Akışı](demo-akisi.md) |
| `VERI_KLASORU`, `BACKEND_ADRES` | Docker'da kendiliğinden ayarlanır | Boş bırakın |

### LLM: EVREN
Uyarlama, Savunma Sanayii Başkanlığı'nın yapay zekâ platformu EVREN üzerinden yapılır ([Karar Kaydı](12-karar-kaydi.md), K20). Model yurt içinde çalışır; dışarı yine yalnızca onaylı soru metni gider.

1. https://evren.ssyz.org.tr adresine e-Devlet ile girin. **API Anahtarları** sayfasından "LLM Çıkarım" anahtarı oluşturun (`evren_llm_...`). Anahtarın son kullanma tarihi vardır; demodan önce bakın.
2. **Kullanım şartlarını** bir kez onaylayın (**Test Alanı** sayfasındaki anahtar kutusu tek tıkla yapar). Onaylanmazsa her istek `403 terms_not_accepted` döner.
3. API Anahtarları sayfasında anahtarın satırını açıp **Düşünme modu**nu kapatın. Açıksa model önce uzun uzun düşünür; yavaşlar ve kredi harcar.
4. `.env`:
   ```
   LLM_SAGLAYICI=evren
   LLM_TABAN_ADRES=https://evren-llmapi.ssyz.org.tr/v1
   LLM_MODEL=qwen3.8-flash-next
   LLM_ANAHTAR=<anahtarınız>
   ```
5. `docker compose up -d --force-recreate backend`

Notlar:
- Kullanım kredi bakiyesinden düşer; hafta içi 09:00–18:00 fiyat iki katıdır. Bir ceviz sorusunun sadeleştirmesi yaklaşık 0,0001 kredi tuttu.
- `deepseek-v4.1-flash` ve `glm-5.3` denendi: 20 soruluk ölçüm 8 dakikada bitmedi, demo için yavaş.
- `429` (hız sınırı) alınırsa `UYARLAMA_ES_ZAMANLI` düşürülür.

Kayıtlar (veritabanı, şifreli BEP dosyaları) `veri` adlı Docker volume'unda durur ve yeniden başlatmada kalır.

## Sık kullanılanlar
```
docker compose up -d              # arka planda başlat
docker compose logs -f backend    # arka uç günlüğü
docker compose down               # durdur (veri kalır)
docker compose down -v            # durdur ve TÜM kayıtları sil
git pull && docker compose up --build   # güncelle
```
Veritabanı şeması değişen bir sürüme geçerken eski veriyi silmek gerekebilir (`docker compose down -v`); şema geçişi yoktur.

## Demo verisi
```
docker compose stop backend && docker compose run --rm sifirla && docker compose up -d
```
Kayıtları, yüklenen kâğıtları ve BEP dosyalarını siler, uydurma öğretmeni ve farklı ayarlı iki uydurma öğrenciyi yeniden ekler. İnternetsiz demo kaydı (`llm_kayit.json`) silinmez; `docker compose down -v` ise onu da siler. `BEP_SIFRE_ANAHTARI` boşsa hiçbir şey silinmeden durur. `sifirla` servisi `docker compose up` ile başlamaz, yalnızca bu komutla çalışır.

## Telefondan bağlanma
Telefon ve bilgisayar **aynı ağda** olmalı. Telefondan `http://localhost:3000` açılmaz; bilgisayarın ağdaki adresi gerekir.

1. Bilgisayarın IP adresini bulun:
   - Linux: `hostname -I`
   - macOS: `ipconfig getifaddr en0`
   - Windows: `ipconfig` komutunda "IPv4 Adresi"
2. Telefonun tarayıcısında `http://<IP adresi>:3000` açın (örnek: `http://192.168.1.23:3000`).
3. Açılmazsa bilgisayarın güvenlik duvarında **3000** numaralı bağlantı noktasına izin verin.

Arayüz kodunda adres yazılı değildir; tarayıcı hangi adresten açıldıysa isteklerini oraya yapar, bu yüzden telefondan da aynen çalışır.

### Salon ağı cihazları birbirinden ayırırsa
Bazı okul ve salon ağları cihazların birbirini görmesini engeller (istemci yalıtımı). Telefon IP adresini yazsanız da açılmaz. Çözüm: bilgisayardan kendi erişim noktanızı açın ve telefonu ona bağlayın.

- Windows: Ayarlar → Ağ ve İnternet → Mobil etkin nokta
- macOS: Sistem Ayarları → Genel → Paylaşım → İnternet Paylaşımı
- Linux: `nmcli device wifi hotspot ssid BEP-Kopru password <parola>`

Sonra telefonda bu ağa bağlanıp yukarıdaki adımı bilgisayarın **yeni** IP adresiyle yineleyin (erişim noktasında genellikle `192.168.137.1`, `192.168.2.1` gibi bir adres olur). Bilgisayarın interneti bu sırada başka bir yoldan (kablo, telefon interneti) sürmelidir; uyarlama için LLM API'sine ulaşmak gerekir.

Son çare: dosyayı telefondan değil bilgisayardan yükleyin.

## İnternet kesilirse
- Giriş, öğrenci listesi, daha önce hazırlanmış kâğıtlar, baskı ve Word çıktısı internetsiz çalışır; OCR da bu sunucudadır.
- Yeni uyarlama LLM API'sine bağlıdır. Demo için yanıtlar daha önce kaydedilebilir ve internetsiz oynatılabilir: gerçek API ile çalışırken `LLM_KAYIT_DOSYASI` verin, kesinti olacaksa `LLM_SAGLAYICI=kayit` yapın. Kayıttan oynatma arayüzde canlı gibi gösterilmez, sağlayıcı "kayit" görünür.

## Veri nereye gider
Öğrenci bilgisi sunucudan çıkmaz; dışarıya (LLM API'sine) yalnızca onaylı soru metni ve en fazla kelime sayısı gider. Öğrenci adı, sınıfı, BEP belgesi, fotoğraf ve kâğıt dosyası gitmez. Dışarı giden her çağrı, gönderilen metinle birlikte `GET /api/v1/giden-veri` ucunda listelenir. Ayrıntı: [Kimlik ve Yetki](06-kimlik-ve-yetki.md).

- Yarışmada yalnızca uydurma öğrenci ve uydurma BEP belgesi kullanılır.
- Yarışma ağında bağlantı HTTP'dir. Gerçek okulda HTTPS ve `Secure` çerez şarttır.
- Gerçek okulda kullanmadan önce hukuki dayanak (örneğin veli açık rızası), aydınlatma metni ve saklama süresi okulla birlikte netleştirilmelidir.

## Sorun giderme
| Belirti | Çözüm |
|---|---|
| `docker compose up` ilk derlemede uzun bekliyor | Normal: Paddle ve OCR modelleri iniyor. İnternet bağlantısını kontrol edin |
| BEP yüklerken "şifreleme anahtarı tanımlı değil" | `.env` içinde `BEP_SIFRE_ANAHTARI` doldurup `docker compose up -d` yapın |
| Uyarlarken "Yapay zekâ hizmetine ulaşılamadı" | `.env` içindeki `LLM_*` değerlerini ve interneti denetleyin; `docker compose logs backend` |
| Günlükte `403 terms_not_accepted` | EVREN kullanım şartları onaylanmamış (yukarıdaki 2. adım) |
| Günlükte `401 unauthorized` | EVREN anahtarı yanlış veya süresi dolmuş; yeni anahtar oluşturun |
| Telefondan açılmıyor | Aynı ağda mı, güvenlik duvarı 3000'e izin veriyor mu, ağ cihazları ayırıyor mu (yukarıdaki erişim noktası yolu) |
| Eski veritabanıyla hata | `docker compose down -v` ile veriyi silip yeniden başlatın |
