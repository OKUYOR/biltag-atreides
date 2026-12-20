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
    "durum": "hazir",
    "ozgun_silinme": "2026-12-20T10:05:00Z"
  },
  "sayfalar": [
    {
      "no": 1,
      "genislik_mm": 210,
      "yukseklik_mm": 297,
      "gorsel": "/api/v1/kagitlar/kagit-001/sayfalar/1",
      "parcalar": [
        { "id": "p1", "tur": "koru", "x_mm": 10, "y_mm": 10, "genislik_mm": 190, "yukseklik_mm": 32, "sabit": false },
        { "id": "p2", "tur": "soru", "soru_id": "soru-1", "x_mm": 15, "y_mm": 50, "genislik_mm": 120, "yukseklik_mm": 12, "ozgun_punto": 12, "sabit": false },
        { "id": "p3", "tur": "koru", "x_mm": 140, "y_mm": 46, "genislik_mm": 55, "yukseklik_mm": 34, "sabit": false },
        { "id": "p4", "tur": "koru", "x_mm": 95, "y_mm": 284, "genislik_mm": 20, "yukseklik_mm": 5, "sabit": true }
      ]
    }
  ],
  "sorular": [
    {
      "id": "soru-1",
      "sira": 1,
      "asil_metin": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?",
      "siklar": null,
      "etiket": "1.",
      "atla": false,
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
        "opendyslexic": false, "harf_araligi": false, "kalin_sayilar": false, "cumle_boslugu": false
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
        "opendyslexic": false, "harf_araligi": false, "kalin_sayilar": false, "cumle_boslugu": false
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

Sayfa ve parçalar:
- Ölçüler milimetredir, başlangıç sol üst köşedir. Örnekteki `p1` başlık, `p3` sorunun yanındaki resim, `p4` sayfa numarasıdır.
- `parcalar` okuma sırasındadır (önce sol sütun). Bir soru birden çok `soru` parçasına bölünebilir; hepsi aynı `soru_id` değerini taşır ve yeni metin ilkine yazılır.
- `koru` parçası `gorsel` içinden kesilip aynen basılır. `soru` parçasının yerine `etiket` ve yeni cümleler yazılır. Kayma kuralı: [Kâğıt Çıktısı](moduller/kagit-ciktisi.md).
- `atla` `true` olan soru değişmez: `asil_islem` ve `asil_cevap` `null` olur, öğrencilerin `sorular` listesinde yer almaz.
- Word kaynaklı kâğıtta veya özgün dosya silindikten sonra `sayfalar` `null` olur.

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

## 6. İşaretlerden ayar önerisi
```json
{
  "uyarlanmis_kagit_id": "uk-1",
  "isaretler": [
    { "soru_id": "soru-1", "sonuc": "dogru", "en_uzun_cumle": 4 },
    { "soru_id": "soru-2", "sonuc": "bos", "en_uzun_cumle": 10 },
    { "soru_id": "soru-3", "sonuc": "bos", "en_uzun_cumle": 9 }
  ],
  "oneri": {
    "ayar": "max_kelime",
    "simdiki": 10,
    "onerilen": 8,
    "gerekce": "Boş kalan 2 sorunun ikisinde de 9 veya daha çok kelimelik cümle var."
  },
  "mesaj": null,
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
| 409 | Sıra dışı işlem | `METIN_ONAYSIZ`, `UYARLANIYOR`, `DURDURULMUS_SORU_VAR`, `KAGIT_ONAYSIZ`, `WORD_DEGIL`, `EPOSTA_KAYITLI` |
| 410 | Özgün dosya 24 saat dolduğu için silindi | `OZGUN_SILINDI` |
| 413 / 415 | Dosya büyük / türü yanlış | `DOSYA_BUYUK`, `DOSYA_TURU` |
| 422 | Geçersiz alan veya okunamayan dosya | `GECERSIZ_ALAN`, `OKUNAMADI`, `SORU_BULUNAMADI` |
| 429 | Çok sık deneme | `COK_SIK` |
| 502 | LLM API'ye veya web sunucusundan arka uca ulaşılamadı | `LLM_ULASILAMADI`, `SUNUCU_ULASILAMADI` |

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
      "ayarlar": { "profil": "okuma_destegi", "max_kelime": 10, "yazi_tipi": "arial", "punto": 14, "satir_araligi": 1.5, "renkli_hece": false, "opendyslexic": false, "harf_araligi": false, "kalin_sayilar": false, "cumle_boslugu": false },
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
`PUT /ogrenciler/{id}/ayarlar` gövdesi. İzin verilenler: `max_kelime` 4/6/8/10/12, `yazi_tipi` arial/verdana, `punto` 14/16/18, `satir_araligi` 1.5/2, `harf_araligi`, `kalin_sayilar`, `cumle_boslugu` (doğru/yanlış). Son dördü verilmezse kayıtlı değer kalır. `profil` değiştirilemez, gönderilmez.
```json
{ "max_kelime": 8, "yazi_tipi": "arial", "punto": 14, "satir_araligi": 1.5, "renkli_hece": false, "opendyslexic": false, "harf_araligi": false, "kalin_sayilar": false, "cumle_boslugu": false }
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
`POST /kagitlar` (`dosya`, `baslik`, `sinif`) → 201. `sayfalar` 4. bölümdeki biçimdedir. `elle_kontrol`, kesir gibi güvenilir okunamayan soruda `true` olur; yalnızca bu yanıtta gelir, kaydedilmez. Böyle soruda `atla` da `true` başlar. `cevap_hesaplanamaz`, soru metni bir görsele gönderme yapıyorsa ("grafik", "şekil", "tablo", "aşağıdaki"…) ya da öncül içeriyorsa (I., II., III.) `true` olur: cevap metinden hesaplanamaz, denetim cevap yerine metnin korunduğunu denetler. O soruda denetimin `islem` ve `cevap` nesnelerine `"hesaplanmadi": true` eklenir (`asil`/`yeni` null) ve ayrıca `"gonderme": { "gecti", "eksik": ["grafik"], "asil_oncul": ["I","II","III"], "yeni_oncul": [...] }` gelir; öteki sorularda bu alanlar yoktur. Kaydedilmez, her yanıtta soru metninden hesaplanır; kâğıdı durdurmaz, soruyu atlamaz.
```json
{
  "kagit": { "id": "kagit-001", "baslik": "Çıkarma Problemleri", "sinif": 3, "ders": "matematik", "kaynak": "fotograf", "durum": "metin_onayi", "ozgun_silinme": "2026-12-20T10:05:00Z" },
  "sayfalar": [],
  "sorular": [
    { "id": "soru-1", "sira": 1, "etiket": "1.", "asil_metin": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?", "siklar": null, "atla": false, "elle_kontrol": false, "cevap_hesaplanamaz": false }
  ]
}
```
(Örnekte `sayfalar` kısaltıldı.) `GET /kagitlar/{id}/sayfalar/{no}` → temizlenmiş sayfa, PNG, 300 dpi. Silindiyse 410.

`PUT /kagitlar/{id}/sorular` bütün soruları alır; yalnızca `asil_metin` ve `atla` değişebilir. Soru eklenip çıkarılamaz, eksik veya fazla `id` 422 döner. Yanıt `POST /kagitlar` ile aynı biçimdedir, `durum` `metin_onaylandi` olur.
```json
{
  "sorular": [
    { "id": "soru-1", "asil_metin": "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?", "atla": false },
    { "id": "soru-2", "asil_metin": "Aşağıdaki şekilde kaç üçgen vardır?", "atla": true }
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
`GET /uyarlanmis-kagitlar/{id}/baski` → 200; onaysızsa 409 `KAGIT_ONAYSIZ`. Öğrenci adı bulunmaz. Parçalar `GET /kagitlar/{id}` yanıtından alınır. Kâğıttaki bütün sorular listelenir; `degisti` `false` ise (`atla` veya asıl soru kullanıldı) soru özgün görüntüsüyle basılır.
```json
{
  "kagit": { "id": "kagit-001", "baslik": "Çıkarma Problemleri", "sinif": 3 },
  "isaret": "□",
  "isaret_no": 1,
  "ayarlar": { "profil": "okuma_destegi", "max_kelime": 10, "yazi_tipi": "arial", "punto": 14, "satir_araligi": 1.5, "renkli_hece": false, "opendyslexic": false, "harf_araligi": false, "kalin_sayilar": false, "cumle_boslugu": false },
  "sorular": [
    { "soru_id": "soru-1", "sira": 1, "etiket": "1.", "degisti": true, "cumleler": ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"] },
    { "soru_id": "soru-2", "sira": 2, "etiket": "2.", "degisti": false, "cumleler": null }
  ]
}
```
`GET /uyarlanmis-kagitlar/{id}/word` → özgün `.docx` dosyasının soru metinleri değişmiş hâli. Onaysızsa 409 `KAGIT_ONAYSIZ`, kâğıt Word'den gelmediyse 409 `WORD_DEGIL`, özgün silindiyse 410.

Sınıf öğretmenin özgün kâğıdını kullanır; sınıf için çıktı üretilmez.

## 12. İşaretler ve ayar önerisi
`POST /uyarlanmis-kagitlar/{id}/cozum/oneri` öğretmenin işaretlerini alır, 6. bölümdeki biçimde döner. Her uyarlanmış soru işaretlenmiş olmalıdır, yoksa 422. Öneri yoksa `oneri` `null` olur ve `mesaj` nedenini yazar.
```json
{ "isaretler": [{ "soru_id": "soru-1", "sonuc": "dogru" }, { "soru_id": "soru-2", "sonuc": "bos" }, { "soru_id": "soru-3", "sonuc": "bos" }] }
```
`POST /uyarlanmis-kagitlar/{id}/cozum/oneri/karar` gövdesi:
```json
{ "kabul": true }
```
→ 200, öğrencinin güncel ayarları. İki durumda da işaretler silinir.
```json
{ "durum": "kabul_edildi", "ayarlar": { "profil": "okuma_destegi", "max_kelime": 8, "yazi_tipi": "arial", "punto": 14, "satir_araligi": 1.5, "renkli_hece": false, "opendyslexic": false, "harf_araligi": false, "kalin_sayilar": false, "cumle_boslugu": false } }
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
