# Demo Akışı (3 dakika)

Senaryo: [UI-UX Rehberi](05-ui-ux-rehberi.md#demo-senaryosu-3-dakika). Kurulum: [Kurulum](kurulum.md). Jüri soruları: [Jüri Soruları](juri-sorulari.md).

Demo kâğıdı `docs/demo/ozgun-kagit.pdf`: okul başlığı, resim ve 3 soru (ceviz, elma, kalem). Basılı bir kopyası masada durur.

Jüri "başka bir kâğıtla dener misiniz?" derse aynı tarzda üç kâğıt daha var. Okul adları ve sorular uydurmadır. Kâğıtlar `python docs/demo/kaynak/uret.py` ile yeniden üretilir.

| Dosya | Sorular |
|---|---|
| `docs/demo/kagit-toplama-cikarma.pdf` | Otobüs, kumbara, manav, kütüphane |
| `docs/demo/kagit-carpma-bolme.pdf` | Simit (bölme), tiyatro, kalem kutusu, bahçe |
| `docs/demo/kagit-karisik.pdf` | Bilye ve kırtasiye (iki adımlı), kitap, çiçekçi |

2026-12-20 ölçümü canlı EVREN ile, arayüz kullanılmadan doğrudan API üzerinden yapıldı. Her kâğıt hem PDF olarak hem de 200 dpi resme çevrilip OCR ile okutuldu, ikisi de iki öğrenciye uyarlandı. 24 soru, 48 uyarlamanın tamamı denetimden geçti. Uyarlama kâğıt başına 24–33 sn sürdü. Resimden okunan metin özgün metinle harfi harfine aynı çıktı. Gerçek telefon fotoğrafı bu kadar temiz değildir; o yüzden telefonla bir kez deneyin. Bu kâğıtlar internetsiz kayda girmez: kayıttan oynatma yalnızca `ozgun-kagit.pdf` ile çalışır.

## Roller
| Rol | Kim | Ne yapar |
|---|---|---|
| Anlatan | Selim | Konuşur, jüri sorularını karşılar |
| Telefon | Mustafa | Fotoğrafı çeker; ekranı yansıtılan telefon onun elinde |
| Laptop | Sinan | Sunucu, yansıtma, yedek yollar. Telefonda bir adım takılırsa aynı adımı laptoptan sürdürür |

## Önceki akşam
1. Sunum laptopunda `git pull && docker compose up --build`. `.env` içinde `BEP_SIFRE_ANAHTARI`, `ORNEK_PAROLA` ve EVREN değerleri dolu olsun ([Kurulum](kurulum.md)). EVREN anahtarının son kullanma tarihine bakın.
2. **Kayıt.** `.env` içine `LLM_KAYIT_DOSYASI=/veri/llm_kayit.json` yazın, `docker compose up -d --force-recreate backend`.
3. Demo verisini sıfırlayın (aşağıdaki komut), sonra demoyu bir kez **PDF ile** yapın: laptoptan `docs/demo/ozgun-kagit.pdf` dosyasını yükleme alanına bırakın (veya alana tıklayıp seçin), metne dokunmadan onay, iki öğrenci, ceviz sorusunda aşağıdaki cümleler, "Geri al", iki kâğıdı onaylama. İnternetsiz yedek yalnızca bu adımları oynatır.
4. Telefondan da bir kez baştan sona deneyin: `http://<laptop IP>:3000`, fotoğraf çek ([Telefondan bağlanma](kurulum.md#telefondan-bağlanma)).
5. Demo videosunu çekin; laptopa, telefona ve USB belleğe koyun.

## Her provadan ve demodan hemen önce
```
docker compose stop backend && docker compose run --rm sifirla && docker compose up -d
```
Kayıtlar, yüklenen kâğıtlar ve BEP dosyaları silinir; internetsiz demo kaydı (`llm_kayit.json`) kalır. Uydurma öğretmen (`ogretmen@ornek.test`, parola `.env` içindeki `ORNEK_PAROLA`) ve iki öğrenci aynı ayarlarla yeniden eklenir: Öğrenci A en çok 10 kelime, Öğrenci B en çok 6 kelime. Ayarlar sabit olduğu için kayıt yeniden eşleşir.

Sonra telefonda ve laptopta giriş yapın, ana sayfada bekleyin. "Dışarı giden veri" paneli boş olmalı.

## Saniye saniye
| Süre | Ekran | Kim | Ne yapılır / söylenir |
|---|---|---|---|
| 0:00–0:20 | Ana sayfa | Anlatan | Sorun: disleksili çocuk matematiği bilir ama uzun soruyu okuyamaz. Öğretmenin her ders ayrı kâğıt hazırlamaya vakti yok. |
| 0:20–0:45 | Kâğıt yükle | Telefon | "Yeni kâğıt" → başlık, sınıf → "Fotoğraf çek" → masadaki kâğıt. "Soruları biz üretmiyoruz; bu öğretmenin elindeki kâğıt." |
| 0:45–1:10 | Okunan metin | Telefon, Anlatan | Fotoğraf ile okunan 3 soru yan yana. Bir hata varsa düzeltilir. "Dışarı giden veri" paneli açılır: "Dışarıya yalnızca bu metin gidecek, öğrenci adı gitmiyor." Onay. |
| 1:10–1:20 | Öğrenci seçimi | Telefon | Öğrenci A ve Öğrenci B işaretlenir, uyarlama başlar. |
| 1:20–1:50 | Karşılaştır ve onayla | Laptop, Anlatan | Beklerken (canlıda yaklaşık 30 sn): "Her öğrenciye kendi ayarına göre ayrı metin." Sonra iki sekme: A'da 10, B'de 6 kelimelik cümleler, altta denetim satırı. |
| 1:50–2:25 | Ceviz sorusu, Düzelt | Laptop, Anlatan | Öğrenci A'da ceviz sorusunda "Düzelt", kutu tam olarak şu üç cümle yapılır: `Ali'nin 48 cevizi var.` / `15 cevizi kardeşinden aldı.` / `Kaç cevizi oldu?` Soru durur: cevap 33 idi, 63 oldu. "Model değil, kod karar verdi; durdurulan soru zorla geçirilemez." |
| 2:25–2:40 | Karşılaştır | Laptop | "Geri al" (Ctrl+Z): soru yeniden denetlenir ve geçer. İki kâğıt onaylanır. |
| 2:40–3:00 | Yazdır | Laptop, Anlatan | Özgün kâğıt ile uyarlanmış kâğıt yan yana, uzaktan: "Hangisi farklı?" Başlık, resim, düzen aynı; yalnızca soru metni değişti. |

Cümleleri harfi harfine yazın: "kaldı" bırakılırsa metin belirsizleşir, kayıttan oynatmada da başka metin eşleşmez.

## Bir adım bozulursa
| Belirti | Ne yapılır |
|---|---|
| Telefon siteyi açamıyor | Laptop sürdürür: aynı adımı laptoptan yapar. Vakit varsa laptoptan erişim noktası açılır ([Kurulum](kurulum.md#salon-ağı-cihazları-birbirinden-ayırırsa)) |
| Fotoğraf kötü okundu (eğik, gölgeli, eksik soru) | Okunan metin ekranında düzeltin; çok bozuksa "Kâğıdı yeniden yükle" ile `docs/demo/ozgun-kagit.pdf` seçin |
| "Yapay zekâ hizmetine ulaşılamadı" veya uyarlama 60 sn'yi geçti | İnternetsiz yedeğe geçin (aşağıda) |
| Ceviz sorusu "aldı" yazılınca durmadı | Söyleyin: "Denetim her bozmayı yakalamaz, son karar öğretmenin" ([Jüri Soruları](juri-sorulari.md)). Videoya geçin |
| Sunucu açılmıyor, ekran donuk | Demo videosu (laptop → telefon → USB) |

### İnternetsiz yedek
1. `.env`: `LLM_SAGLAYICI=kayit`, sonra `docker compose up -d --force-recreate backend`.
2. Sıfırlama komutu, giriş.
3. Fotoğraf yerine laptoptan `docs/demo/ozgun-kagit.pdf` yüklenir: yeni bir fotoğraf her seferinde biraz farklı okunur, kayıtla eşleşmez. Metne dokunmadan onay.
4. Akış aynı. Ekranda sağlayıcı "kayit" görünür, "giden veri"ye yeni satır eklenmez. Jüriye söyleyin: "İnternet kesildi; bunlar az önce kaydedilmiş yanıtlar."

Kaydedilmemiş bir adımda (başka cümle, "Yeniden üret") soru durur ya da hata verir. Canlıya dönmek için `LLM_SAGLAYICI=evren` yapılır ve arka uç yeniden oluşturulur.

## Prova kaydı
| Tarih | Nerede | Yol | Sonuç |
|---|---|---|---|
| 2026-12-20 | Geliştirme laptopu, Docker, API üzerinden (arayüzsüz) | Canlı EVREN (`qwen3.8-flash-next`), PDF, kayıt açık | İki koşu. 3 soru × 2 öğrenci denetimden geçti, uyarlama 28,2 ve 26,2 sn. İkinci koşuda "aldı" ile soru durdu (33 → 63), geri alınca geçti, iki kâğıt onaylandı ve baskı açıldı |
| 2026-12-20 | Aynı, sıfırlamadan sonra | Kayıttan, konteynerin ağı kapalı (`--network none`) | Aynı sonuç, uyarlama 0,1 sn, sağlayıcı "kayit", giden veri 0 satır |

Bitti ölçütü için sunum laptopunda arayüzden ve telefondan 3 tam prova gerekir; biri internet kapalıyken. Her provayı bu tabloya ekleyin.
