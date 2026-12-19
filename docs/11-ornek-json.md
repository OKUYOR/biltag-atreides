# Örnek JSON Çıktısı

Biçim modelden bağımsızdır; hangi LLM seçilirse seçilsin aynı kalır. Ceviz örneğindeki denetim sonuçları küçük bir deneme betiğiyle çalıştırılıp doğrulandı.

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
          "durum": "gecti"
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
          "durum": "gecti"
        }
      ]
    }
  ],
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
