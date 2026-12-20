# Fonksiyonel Gereksinimler

Öncelik: **M** = mutlaka, **S** = olmalı, **C** = ilk sürümden sonra. SRS 1.0'dan sapmaların gerekçesi: [Karar Kaydı](12-karar-kaydi.md).

## Hesap ve öğrenci kaydı
| ID | Gereksinim | Ö |
|---|---|---|
| FR-01 | Öğretmen e-posta ve parola ile kayıt olur, giriş ve çıkış yapar | M |
| FR-02 | Öğretmen öğrenci tanımlar: ad, sınıf | M |
| FR-03 | Öğretmen kısa formda uyarlama ayarlarını seçer; formda tanı sorulmaz | M |
| FR-04 | Öğrenciye BEP belgesi (.pdf, .docx) eklenir; sistem içeriğini yorumlamaz, dış API'ye göndermez | S |
| FR-05 | Öğretmen yalnızca kendi öğrencilerini ve kâğıtlarını görür | M |
| FR-06 | Öğrenci silinince ayarları, BEP belgesi ve kâğıtları da silinir | M |

## Girdi
| ID | Gereksinim | Ö |
|---|---|---|
| FR-10 | Boş kâğıdın fotoğrafı (.jpg, .png, .webp) düzleştirilir, gölgesi temizlenir ve sunucudaki OCR ile okunur; metinle birlikte yeri de alınır | M |
| FR-11 | Metin içeren PDF'te metin ve yeri doğrudan dosyadan alınır | M |
| FR-12 | Taranmış (metin içermeyen) PDF, OCR hattına yönlendirilir | S |
| FR-13 | Metin sorulara bölünür; öğretmen okunan metni düzeltip onaylar. Onaydan önce dış API'ye hiçbir şey gitmez | M |
| FR-14 | Özgün dosya ve sayfa görüntüleri yalnızca sunucuda durur, en geç 24 saatte kendiliğinden silinir | M |
| FR-15 | Dosya olmadan sınıf + ders + kazanımdan kâğıt üretilir | C |
| FR-16 | .docx dosyasında yalnızca soru metinleri değişir, gerisi aynı kalır; çıktı yine .docx olur | S |
| FR-17 | Öğretmen bir soruyu "değiştirme" diye işaretleyebilir; o soru dış API'ye gitmez ve özgün hâliyle kalır | M |

## Uyarlama
| ID | Gereksinim | Ö |
|---|---|---|
| FR-20 | Uzun ve devrik cümleler, öznesi başta kısa cümlelere bölünür | M |
| FR-21 | Seçilen her öğrenci için metin **ayrı** üretilir; üretim o öğrencinin ayarlarına uyar | M |
| FR-22 | Sorunun zorluğu değişmez: şık sayısı azaltılmaz, ipucu eklenmez, soru atlanmaz | M |
| FR-23 | Otizm profili: adım kartları ve sade ikonlar | C |
| FR-24 | Hafif zihinsel yetersizlik profili | C |

## Denetim
| ID | Gereksinim | Ö |
|---|---|---|
| FR-30 | Sayılar korunur: eksik veya yeni sayı varsa soru durdurulur | M |
| FR-31 | İki metnin işlemi ayrı çağrılarla çıkarılır, kod karşılaştırır | M |
| FR-32 | Cevabı **kod** hesaplar; iki cevap farklıysa soru durdurulur | M |
| FR-33 | Olumsuzluk ve koşul kelimeleri (değil, hariç, yalnızca, en az, en fazla) korunur | M |
| FR-34 | Cümle uzunluğu öğrencinin sınırını aşarsa yeniden üretilir; düzelmezse uyarı verilir | M |
| FR-35 | Şıklı soruda şıklar sırası ve içeriğiyle aynı kalır | M |
| FR-36 | Başarısız soru en çok 2 kez yeniden üretilir, sonra gerekçesiyle durdurulur | M |
| FR-37 | İkinci bir YZ çağrısı anlam kaymasına bakıp öğretmene uyarı notu yazar; kâğıdı **durdurmaz** | S |

## Onay ve çıktı
| ID | Gereksinim | Ö |
|---|---|---|
| FR-40 | Öğretmen eski ve yeni hâli yan yana görür, düzeltebilir, onaylar; düzeltilen metin yeniden denetlenir | M |
| FR-41 | Onaysız veya durdurulmuş soru içeren kâğıt yazdırılamaz | M |
| FR-42 | Öğrencinin kâğıdı öğretmenin kendi kâğıdıdır: yalnızca soru metinleri değişir; başlık, logo, resim, tablo ve şıklar özgün görüntü olarak kalır. Fotoğraf ve PDF'te çıktı PDF'tir | M |
| FR-43 | Renkli hece ve OpenDyslexic öğrenci ayarından açılabilir; varsayılan kapalıdır ve açılınca "kâğıt farklı görünür" uyarısı çıkar | S |
| FR-44 | Uyarlanmış metnin sesli okuma dosyası (MP3) üretilir | C |
| FR-45 | Yeni metin uzunsa altındaki içerik aşağı kayar, gerekirse sayfa eklenir; hiçbir içerik kırpılmaz veya üst üste binmez | M |

## Çözülmüş kâğıttan öneri
| ID | Gereksinim | Ö |
|---|---|---|
| FR-50 | Öğretmen, uyarlanmış kâğıttaki her soruyu doğru, yanlış veya boş diye işaretler; çözülmüş kâğıdın fotoğrafı **yüklenmez** | S |
| FR-51 | İşaretlenmemiş soru varken öneri istenemez | S |
| FR-52 | Sistem kurallarla ayar önerir; öneri öğretmen kabul etmeden uygulanmaz | S |
| FR-53 | İşaretler öneri sonuçlanınca silinir; geçmiş tutulmaz | S |

## Gizlilik
| ID | Gereksinim | Ö |
|---|---|---|
| FR-60 | Dış API'ye yalnızca onaylı soru metni ve sayısal ayarlar gider; öğrenci adı, sınıfı, BEP belgesi ve fotoğraf gitmez | M |
| FR-61 | "Dışarı giden veri" paneli, gönderilen metni ve bayt sayısını aynen gösterir | S |

## Fonksiyonel olmayan gereksinimler
| ID | Gereksinim |
|---|---|
| NFR-01 | Öğrenci kaydı, BEP belgesi ve fotoğraf sunucudan çıkmaz |
| NFR-02 | 5-6 soruluk sayfa için öğrenci başına ≤ 20 sn (**hedef, ölçülmedi**; yeniden üretim süreyi uzatır) |
| NFR-03 | LLM dış API olduğu için uyarlama internet ister; bağlantı yoksa kayıtlar ve hazır kâğıtlar açılır, uyarlama açık bir hata verir |
| NFR-04 | Akış en fazla 3 adım: yükle, okunan metni onayla, kâğıdı onayla |
| NFR-05 | Yüksek kontrast, serifsiz yazı tipi, en az 1,5 satır aralığı |
| NFR-06 | LLM sağlayıcısı kod değişmeden, ayarla değiştirilebilir |
