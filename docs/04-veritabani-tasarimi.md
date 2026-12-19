# Veritabanı Tasarımı

**11 tablo, SQLite.** Kimlikler `uuid` metni, zamanlar UTC. Alan adları JSON ile aynı (Türkçe, ASCII).

## Gruplar
| Grup | Tablolar |
|---|---|
| Hesap | ogretmenler, oturumlar |
| Öğrenci | ogrenciler, ogrenci_ayarlari, bep_belgeleri |
| Kâğıt | kagitlar, sorular, uyarlanmis_kagitlar, uyarlanmis_sorular |
| Öneri (geçici) | cozum_isaretleri |
| Sistem | api_kayitlari |

## Tablolar
**ogretmenler**: id PK · eposta UNIQUE · parola_ozeti · ad · olusturma
**oturumlar**: id PK · ogretmen_id FK · jeton_ozeti UNIQUE · bitis · olusturma

**ogrenciler**: id PK · ogretmen_id FK · ad · sinif · olusturma
**ogrenci_ayarlari**: ogrenci_id PK/FK · profil (`okuma_destegi`) · max_kelime (varsayılan 10) · yazi_tipi (`arial|verdana`) · punto (14) · satir_araligi (1.5) · renkli_hece (0) · opendyslexic (0) · guncelleme
**bep_belgeleri**: id PK · ogrenci_id FK UNIQUE · dosya_adi · sifreli_yol · boyut · yukleme

**kagitlar**: id PK · ogretmen_id FK · baslik · sinif · ders (`matematik`) · kaynak (`fotograf|docx|pdf`) · durum (`metin_onayi|metin_onaylandi|uyarlaniyor|hazir`) · sayfalar json NULL (parçalar) · ozgun_yol NULL · ozgun_silinme NULL (en geç 24 saat sonra) · olusturma
**sorular**: id PK · kagit_id FK · sira · etiket (`1.` gibi) · asil_metin (onaylı) · siklar json NULL · atla (0/1, 1 ise soru değişmez) · asil_islem NULL · asil_cevap NULL · UNIQUE(kagit_id, sira)
**uyarlanmis_kagitlar**: id PK · kagit_id FK · ogrenci_id FK · isaret_no (□ yanındaki numara) · ayarlar json (üretim anındaki kopya) · durum (`onaya_hazir|durduruldu|onaylandi`) · onay_zamani · UNIQUE(kagit_id, ogrenci_id)
**uyarlanmis_sorular**: id PK · uyarlanmis_kagit_id FK · soru_id FK · metin · islem · cevap · denetim json · uyari_notu NULL · gerekce NULL · deneme · durum (`gecti|durduruldu`) · elle_duzeltildi · asli_kullanildi

**cozum_isaretleri**: id PK · uyarlanmis_soru_id FK UNIQUE · sonuc (`dogru|yanlis|bos`)
**api_kayitlari**: id PK · ogretmen_id FK · amac (`uyarlama|islem_cikarma|uyari`) · giden_metin · giden_bayt · model · sure_ms · olusturma

## Bütünlük kuralları
1. Öğrenci silinince CASCADE: ayarlar, BEP kaydı ve dosyası, uyarlanmış kâğıtlar ve soruları, işaretler.
2. `profil` bir tanı adı değildir. Formda tanı sorulmaz, veritabanında tanı alanı yoktur.
3. `cozum_isaretleri` öneri kabul veya reddedilince silinir (FR-53).
4. `api_kayitlari` öğrenci kimliği taşımaz; yalnızca paneldeki metni gösterir.
5. `durduruldu` durumunda soru varken kâğıt `onaylandi` olamaz.
6. `ozgun_silinme` zamanı geçince özgün dosya ve sayfa görüntüleri silinir; metinler ve uyarlamalar kalır.
7. BEP dosyası diske şifreli yazılır; anahtar ortam değişkenindedir.
