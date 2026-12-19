# Örnek JSON Çıktısı

Bölüm 1-6 örnek verileri, 7-13 bütün uçların [API sözleşmesini](#api-sözleşmesi) içerir. Biçim modelden bağımsızdır; hangi LLM seçilirse seçilsin aynı kalır. Ceviz örneğindeki denetim sonuçları küçük bir deneme betiğiyle çalıştırılıp doğrulandı.

## 1. Dış API'ye giden istek (uyarlama)
Öğrenci adı, sınıfı, kimliği ve BEP bilgisi **yoktur**.
```json
{
  "gorev": "uyarlama",
  "soru_metni": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?",
  "siklar": null,
  "ayarlar": { "max_kelime": 10 }
}
```

## 2. LLM'in döndürdüğü uyarlama
Model cevap veya "doğru" bilgisi **döndürmez**; bunlara kod karar verir.
```json
{
  "cumleler": [
    "Ali'nin 48 cevizi var.",
    "15 cevizi kardeşine verdi.",
    "Kaç cevizi kaldı?"
  ]
}
```

## 3. İşlem çıkarma yanıtı
Asıl ve uyarlanmış metin için **ayrı ayrı** istenir. Model diğer metni görmez.
```json
{
  "islem": "48 - 15",
  "soru_hedefi": "kalan ceviz sayısı",
  "cozulebilir": true
}
```

## 4. Sunucunun ürettiği sonuç (iki öğrenci)
`GET /api/v1/kagitlar/{id}` yanıtı. Yalnızca `ogrenci_id` taşır; adı arayüz sunucudaki kayıttan alır.
```json
{
  "surum": "1.0",
  "kagit": {
    "id": "kagit-001",
    "baslik": "Çıkarma Problemleri",
    "sinif": 3,
    "ders": "matematik",
    "kaynak": "fotograf",
    "durum": "hazir"
  },
  "sorular": [
    {
      "id": "soru-1",
      "sira": 1,
      "asil_metin": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?",
      "siklar": null,
      "asil_islem": "48 - 15",
      "asil_cevap": "33"
    }
  ],
  "uyarlanmis_kagitlar": [
    {
      "id": "uk-1",
      "ogrenci_id": "ogr-a",
      "isaret": "□",
      "isaret_no": 1,
      "ayarlar": {
        "profil": "okuma_destegi",
        "max_kelime": 10,
        "yazi_tipi": "arial",
        "punto": 14,
        "satir_araligi": 1.5,
        "renkli_hece": false,
        "opendyslexic": false
      },
      "durum": "onaya_hazir",
      "sorular": [
        {
          "id": "us-1",
          "soru_id": "soru-1",
          "cumleler": [
            "Ali'nin 48 cevizi var.",
            "15 cevizi kardeşine verdi.",
            "Kaç cevizi kaldı?"
          ],
          "islem": "48 - 15",
          "cevap": "33",
          "denetim": {
            "sayilar": { "gecti": true, "asil": ["48", "15"], "yeni": ["48", "15"] },
            "islem": { "gecti": true, "asil": "48 - 15", "yeni": "48 - 15" },
            "cevap": { "gecti": true, "asil": "33", "yeni": "33" },
            "olumsuzluk_kosul": { "gecti": true, "eksik": [], "fazla": [] },
            "siklar": { "gecti": true },
            "cumle_uzunlugu": { "gecti": true, "sinir": 10, "en_uzun": 4 }
          },
          "uyari_notu": null,
          "deneme": 1,
          "elle_duzeltildi": false,
          "asli_kullanildi": false,
          "durum": "gecti",
          "gerekce": null
        }
      ]
    },
    {
      "id": "uk-2",
      "ogrenci_id": "ogr-b",
      "isaret": "□",
      "isaret_no": 2,
      "ayarlar": {
        "profil": "okuma_destegi",
        "max_kelime": 6,
        "yazi_tipi": "arial",
        "punto": 14,
        "satir_araligi": 1.5,
        "renkli_hece": false,
        "opendyslexic": false
      },
      "durum": "onaya_hazir",
      "sorular": [
        {
          "id": "us-2",
          "soru_id": "soru-1",
          "cumleler": [
            "Ali'nin 48 cevizi var.",
            "Kardeşine 15 ceviz verdi.",
            "Kaç cevizi kaldı?"
          ],
          "islem": "48 - 15",
          "cevap": "33",
          "denetim": {
            "sayilar": { "gecti": true, "asil": ["48", "15"], "yeni": ["48", "15"] },
            "islem": { "gecti": true, "asil": "48 - 15", "yeni": "48 - 15" },
            "cevap": { "gecti": true, "asil": "33", "yeni": "33" },
            "olumsuzluk_kosul": { "gecti": true, "eksik": [], "fazla": [] },
            "siklar": { "gecti": true },
            "cumle_uzunlugu": { "gecti": true, "sinir": 6, "en_uzun": 4 }
          },
          "uyari_notu": null,
          "deneme": 1,
          "elle_duzeltildi": false,
          "asli_kullanildi": false,
          "durum": "gecti",
          "gerekce": null
        }
      ]
    }
  ],
  "ilerleme": null,
  "uretim": { "saglayici": "SECILMEDI", "model": "SECILMEDI" }
}
```

## 5. Durdurulan soru ("verdi" yerine "aldı")
Sayı kontrolü bu hatayı **yakalamaz**, çünkü 48 ve 15 iki metinde de vardır. Yakalayan, işlem ve cevap kontrolüdür.
```json
{
  "id": "us-1",
  "soru_id": "soru-1",
  "cumleler": [
    "Ali'nin 48 cevizi var.",
    "15 cevizi kardeşinden aldı.",
    "Kaç cevizi oldu?"
  ],
  "islem": "48 + 15",
  "cevap": "63",
  "denetim": {
    "sayilar": { "gecti": true, "asil": ["48", "15"], "yeni": ["48", "15"] },
    "islem": { "gecti": false, "asil": "48 - 15", "yeni": "48 + 15" },
    "cevap": { "gecti": false, "asil": "33", "yeni": "63" },
    "olumsuzluk_kosul": { "gecti": true, "eksik": [], "fazla": [] },
    "siklar": { "gecti": true },
    "cumle_uzunlugu": { "gecti": true, "sinir": 10, "en_uzun": 4 }
  },
  "uyari_notu": null,
  "deneme": 3,
  "elle_duzeltildi": false,
  "asli_kullanildi": false,
  "durum": "durduruldu",
  "gerekce": "İşlem değişti: asıl soruda 48 - 15 = 33, yeni hâlinde 48 + 15 = 63."
}
```

## 6. Çözülmüş kâğıttan ayar önerisi
```json
{
  "uyarlanmis_kagit_id": "uk-1",
  "isaretler": [
    { "soru_id": "soru-1", "kutu": "dolu", "sonuc": "dogru", "en_uzun_cumle": 4 },
    { "soru_id": "soru-2", "kutu": "bos", "sonuc": "bos", "en_uzun_cumle": 10 },
    { "soru_id": "soru-3", "kutu": "bos", "sonuc": "bos", "en_uzun_cumle": 9 }
  ],
  "oneri": {
    "ayar": "max_kelime",
    "simdiki": 10,
    "onerilen": 8,
    "gerekce": "Boş kalan 2 sorunun ikisinde de 9 veya daha çok kelimelik cümle var."
  },
  "durum": "ogretmen_onayi_bekliyor"
}
```

# API sözleşmesi

Üç kol da bu biçimlere uyar: B kolu sahte veriyi, A ve C kolları gerçek yanıtı buradan üretir. Alan eklemek veya değiştirmek gerekirse önce bu belge değişir.

## 7. Ortak kurallar
- Bütün yollar `/api/v1` altındadır. Yalnızca `GET /healthz` kökte durur.
- Tarayıcı her zaman kendi açıldığı adresteki `/api/v1` yoluna gider; web sunucusu isteği arka uca iletir. Arayüz kodunda `localhost` veya arka uç adresi **yazmaz**, yoksa telefondan çalışmaz.
- Oturum çerezdedir. Zamanlar UTC ve ISO 8601. Dosyalar `multipart/form-data` ile, `dosya` alanında gelir.
- Silme ve çıkış `204` döner, gövde yoktur.

Bütün hatalar (422 dahil) aynı biçimdedir. `mesaj` öğretmene gösterilebilecek sade Türkçedir.
```json
{ "hata": { "kod": "DURDURULMUS_SORU_VAR", "mesaj": "Durdurulan 1 soru var. Önce düzeltin, yeniden üretin veya asıl soruyu kullanın." } }
```
| Durum | Ne zaman | Örnek `kod` |
|---|---|---|
| 401 | Giriş yok veya parola yanlış | `GIRIS_GEREKLI`, `GIRIS_HATALI` |
| 404 | Kayıt yok **veya başkasının** | `BULUNAMADI` |
| 409 | Sıra dışı işlem | `METIN_ONAYSIZ`, `UYARLANIYOR`, `DURDURULMUS_SORU_VAR`, `KAGIT_ONAYSIZ`, `EPOSTA_KAYITLI` |
| 413 / 415 | Dosya büyük / türü yanlış | `DOSYA_BUYUK`, `DOSYA_TURU` |
| 422 | Geçersiz alan veya okunamayan dosya | `GECERSIZ_ALAN`, `OKUNAMADI`, `KOSE_BULUNAMADI` |
| 429 | Çok sık deneme | `COK_SIK` |
| 502 | LLM API'ye ulaşılamadı | `LLM_ULASILAMADI` |

## 8. Hesap
`POST /hesap/kayit` → 201 ve oturum açılır
```json
{ "ad": "Örnek Öğretmen", "eposta": "ogretmen@ornek.test", "parola": "ornek-parola" }
```
`POST /hesap/giris` → 200
```json
{ "eposta": "ogretmen@ornek.test", "parola": "ornek-parola" }
```
İkisinin ve `GET /hesap/ben` ucunun yanıtı aynıdır. `ben`, sayfa açılınca girişin sürüp sürmediğini öğrenmek içindir; giriş yoksa 401.
```json
{ "id": "ogretmen-1", "ad": "Örnek Öğretmen", "eposta": "ogretmen@ornek.test" }
```
`POST /hesap/cikis` → 204

## 9. Öğrenciler
`GET /ogrenciler` → 200
```json
{
  "ogrenciler": [
    {
      "id": "ogr-a",
      "ad": "Öğrenci A",
      "sinif": 3,
      "ayarlar": { "profil": "okuma_destegi", "max_kelime": 10, "yazi_tipi": "arial", "punto": 14, "satir_araligi": 1.5, "renkli_hece": false, "opendyslexic": false },
      "bep": { "dosya_adi": "bep-ornek.pdf", "boyut": 48213, "yukleme": "2026-12-19T10:00:00Z" }
    }
  ]
}
```
Belge yoksa `bep` `null` olur. `POST /ogrenciler` (201), `GET /ogrenciler/{id}`, `PATCH /ogrenciler/{id}` ve `PUT /ogrenciler/{id}/ayarlar` listedeki öğrenci nesnesinin aynısını döner. `DELETE /ogrenciler/{id}` → 204.

`POST /ogrenciler` gövdesi; `PATCH` aynı alanlardan yalnızca değişenleri alır:
```json
{ "ad": "Öğrenci A", "sinif": 3 }
```
`PUT /ogrenciler/{id}/ayarlar` gövdesi. İzin verilenler: `max_kelime` 6/8/10, `yazi_tipi` arial/verdana, `punto` 14/16. `profil` ve `satir_araligi` değiştirilemez, gönderilmez.
```json
{ "max_kelime": 8, "yazi_tipi": "arial", "punto": 14, "renkli_hece": false, "opendyslexic": false }
```
`POST /ogrenciler/{id}/bep` (`dosya`) → 201 ve `bep` nesnesi. `GET /ogrenciler/{id}/bep` → dosyanın kendisi. `DELETE /ogrenciler/{id}/bep` → 204.

## 10. Kâğıt girişi
Kâğıdın `durum` sırası: `metin_onayi` → `metin_onaylandi` → `uyarlaniyor` → `hazir`.

`GET /kagitlar` → 200, yeniden eskiye
```json
{
  "kagitlar": [
    { "id": "kagit-001", "baslik": "Çıkarma Problemleri", "sinif": 3, "ders": "matematik", "kaynak": "fotograf", "durum": "hazir", "soru_sayisi": 1, "ogrenci_sayisi": 2, "olusturma": "2026-12-19T10:05:00Z" }
  ]
}
```
`POST /kagitlar` (`dosya`, `baslik`, `sinif`) → 201. `elle_kontrol`, şekil veya kesir gibi güvenilir okunamayan soruda `true` olur; yalnızca bu yanıtta gelir, kaydedilmez.
```json
{
  "kagit": { "id": "kagit-001", "baslik": "Çıkarma Problemleri", "sinif": 3, "ders": "matematik", "kaynak": "fotograf", "durum": "metin_onayi" },
  "sorular": [
    { "id": "soru-1", "sira": 1, "asil_metin": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?", "siklar": null, "elle_kontrol": false }
  ]
}
```
`PUT /kagitlar/{id}/sorular` onaylanan metnin tamamını alır. Sıra, listedeki sıradır; yeni sorunun `id` alanı `null`, listede olmayan soru silinir. Yanıt `POST /kagitlar` ile aynı biçimdedir, `durum` `metin_onaylandi` olur.
```json
{
  "sorular": [
    { "id": "soru-1", "asil_metin": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?", "siklar": null },
    { "id": null, "asil_metin": "Bir kutuda kaç kalem vardır?", "siklar": ["3", "4", "5", "6"] }
  ]
}
```
Uyarlanmış kâğıdın metni sonradan değiştirilirse **bütün uyarlamaları silinir**. Uyarlama sürerken 409 `UYARLANIYOR`.

## 11. Uyarlama ve onay
`POST /kagitlar/{id}/uyarla`
```json
{ "ogrenci_idleri": ["ogr-a", "ogr-b"] }
```
→ 202, iş arka planda sürer:
```json
{ "kagit_id": "kagit-001", "durum": "uyarlaniyor" }
```
**Aynı öğrenci için ikinci kez çağrılırsa** o öğrencinin eski sonucu ve onayı silinir, yeniden üretilir; `isaret_no` aynı kalır. Diğer öğrencilerin kâğıtlarına dokunulmaz.

`GET /kagitlar/{id}` 4. bölümdeki biçimdedir ve 2 saniyede bir sorulur. İş sürerken `uyarlanmis_kagitlar` yalnızca bitenleri taşır ve `ilerleme` doludur, diğer zamanlarda `null`:
```json
{ "ilerleme": { "tamamlanan": 3, "toplam": 10 } }
```

`PATCH /uyarlanmis-sorular/{id}` elle düzeltir ve yeniden denetler:
```json
{ "cumleler": ["Ali'nin 48 cevizi var.", "15 cevizi kardeşinden aldı.", "Kaç cevizi oldu?"] }
```
`POST /uyarlanmis-sorular/{id}/yeniden-uret` ve `POST /uyarlanmis-sorular/{id}/asli-kullan` gövde almaz. Üçü de 200 ile uyarlanmış soru nesnesini (4. ve 5. bölüm) döner. Onaylanmış kâğıtta çağrılırlarsa onay düşer. Asıl soru kullanılınca `cumleler` tek elemanlı asıl metindir ve `asli_kullanildi` `true` olur.

`POST /uyarlanmis-kagitlar/{id}/onay` → 200; durdurulan soru varsa 409.
```json
{ "id": "uk-1", "durum": "onaylandi", "onay_zamani": "2026-12-19T10:12:00Z" }
```
`GET /uyarlanmis-kagitlar/{id}/baski` → 200; onaysızsa 409 `KAGIT_ONAYSIZ`. Öğrenci adı bulunmaz.
```json
{
  "kagit": { "id": "kagit-001", "baslik": "Çıkarma Problemleri", "sinif": 3 },
  "isaret": "□",
  "isaret_no": 1,
  "ayarlar": { "profil": "okuma_destegi", "max_kelime": 10, "yazi_tipi": "arial", "punto": 14, "satir_araligi": 1.5, "renkli_hece": false, "opendyslexic": false },
  "sorular": [
    { "sira": 1, "cumleler": ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"], "siklar": null }
  ]
}
```
Sınıf kâğıdı (○), `GET /kagitlar/{id}` içindeki `asil_metin` alanlarından basılır; ayrı ucu yoktur.

## 12. Çözülmüş kâğıt
`POST /uyarlanmis-kagitlar/{id}/cozum` (`dosya`, `sayfa`) → 200
```json
{ "uyarlanmis_kagit_id": "uk-1", "sayfa": 1, "isaretler": [{ "soru_id": "soru-1", "kutu": "dolu" }, { "soru_id": "soru-2", "kutu": "bos" }, { "soru_id": "soru-3", "kutu": "belirsiz" }] }
```
`POST /uyarlanmis-kagitlar/{id}/cozum/oneri` öğretmenin düzelttiği işaretleri alır, 6. bölümdeki biçimde döner. Öneri yoksa `oneri` `null` olur ve `mesaj` nedenini yazar.
```json
{ "isaretler": [{ "soru_id": "soru-1", "kutu": "dolu", "sonuc": "dogru" }, { "soru_id": "soru-2", "kutu": "bos", "sonuc": "bos" }, { "soru_id": "soru-3", "kutu": "bos", "sonuc": "bos" }] }
```
`POST /uyarlanmis-kagitlar/{id}/cozum/oneri/karar` gövdesi:
```json
{ "kabul": true }
```
→ 200, öğrencinin güncel ayarları. İki durumda da işaretler silinir.
```json
{ "durum": "kabul_edildi", "ayarlar": { "profil": "okuma_destegi", "max_kelime": 8, "yazi_tipi": "arial", "punto": 14, "satir_araligi": 1.5, "renkli_hece": false, "opendyslexic": false } }
```

## 13. Dışarı giden veri
`GET /giden-veri` → 200, öğretmenin son 100 çağrısı
```json
{
  "toplam_bayt": 214,
  "kayitlar": [
    { "zaman": "2026-12-19T10:06:00Z", "amac": "uyarlama", "giden_metin": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?", "giden_bayt": 214, "model": "SECILMEDI" }
  ]
}
```
