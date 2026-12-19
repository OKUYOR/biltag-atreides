# Kimlik Doğrulama ve Yetkilendirme

## Kimlik doğrulama
- E-posta + parola. Parola **argon2id** ile özetlenir; düz metin saklanmaz, loglanmaz.
- Oturum: rastgele jeton, `HttpOnly` ve `SameSite=Lax` çerezde; veritabanında yalnızca özeti. Süre 12 saat, çıkışta silinir.
- Giriş ve kayıt uçlarında hız sınırı vardır.

## Yetkilendirme
Tek rol: **öğretmen**. Yönetici rolü yoktur.
- Her öğrenci ve kâğıt bir öğretmene aittir; sorgular `ogretmen_id` ile süzülür.
- Başkasının kaydına erişim **404** döner, kaydın varlığı belli edilmez.
- BEP dosyası doğrudan adresle açılmaz; indirme ucu sahipliği kontrol eder.

## Veri nereye gider
| Veri | Sunucuda | Dış LLM API'de |
|---|---|---|
| Öğrenci adı, sınıfı | Saklanır | **Gitmez** |
| BEP belgesi | Şifreli saklanır | **Gitmez** |
| Tanı | Sorulmaz | **Gitmez** |
| Boş kâğıt (fotoğraf, PDF, Word) | En çok 24 saat, sonra kendiliğinden silinir | **Gitmez** |
| Çözülmüş kâğıt | İstenmez, yüklenmez | **Gitmez** |
| Onaylı soru metni | Saklanır | Gider |
| En fazla kelime sayısı | Saklanır | Gider |

Okunan metinde okul, öğretmen veya öğrenci adı kalmış olabilir. "Ad Soyad", "Okul", "Sınıf", "No" satırları soru metnine alınmaz ve dışarı gitmez (kâğıtta görüntü olarak kalır), kalanı öğretmen metin onayında görür.

## KVKK notları
- BEP belgesi sağlık bilgisi içerebilir; KVKK'da özel nitelikli kişisel veridir. Gerçek okulda kullanmadan önce hukuki dayanak (ör. veli açık rızası), aydınlatma metni ve saklama süresi okulla birlikte netleştirilmelidir.
- **Yarışmada yalnızca uydurma öğrenci ve uydurma BEP belgesi kullanılır.**
- "0 bayt dışarı" veya "%100 KVKK uyumlu" **denmez**: LLM dış API'dir ve soru metni dışarı gider. Doğru cümle: "Öğrenci bilgisi sunucudan çıkmaz; dışarıya yalnızca soru metni gider."
- Yarışmada yerel ağ HTTP'dir; okul kurulumunda HTTPS ve `Secure` çerez şarttır.
