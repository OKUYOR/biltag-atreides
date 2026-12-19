# Jüri Soruları

Sahnede sözle verilecek kısa cevaplar. Ölçülmemiş şey ölçülmüş gibi söylenmez.

## ChatGPT'den farkı ne?
ChatGPT sadeleştirir; sorunun bozulup bozulmadığını kontrol etmek öğretmene kalır. Biz modele
cevabı ve kararı bırakmıyoruz: model cümleleri ve işlemi yazar, sayıları, işlemi, cevabı,
olumsuzluk ve koşul kelimelerini ve şıkları **kod** karşılaştırır. Fark varsa soru durur ve zorla
geçirilemez. Ayrıca çıkan kâğıt öğretmenin kendi kâğıdıdır: yalnızca soru metinleri değişir.

Göstermek için: ceviz sorusunda "verdi" yerine "aldı" yazın. Sayılar aynı kalır, cevap 33 yerine
63 olur ve soru durur.

## Model iki metinde aynı hatayı yaparsa?
O hatayı denetim **yakalayamaz**. Ölçümde buna benzer bir örnek gördük: soru "kaç tepsi
kullandı?" diye bozulduğunda model yine eski işlemi yazdı ve soru geçti; 20 bozuk sorunun ilk
ölçümde 19'u yakalandı. İki metnin işlemi ayrı çağrılarla çıkarılır, yani model diğer
metni görmez; ama ikisinde de aynı biçimde yanılabilir. Bu yüzden son onay öğretmendedir: eski ve
yeni metni yan yana görür. İsteğe bağlı uyarı notu (ayrı bir çağrı iki metni okur) dikkat çeker,
fakat soruyu durdurmaz ve güvence değildir. "Hatasız" demiyoruz.

Bilinen diğer sınırlar: "-ma/-me", "-sız" ekiyle kurulan olumsuzluğu kelime listesi görmez; yazıyla
sayıları ("iki katı", "yarısı") sayı kontrolü saymaz; tek işlemle çözülmeyen soru
"denetlenemedi" diye durur ve asıl soru kullanılır.

## OCR sayıyı yanlış okursa?
Denetim bunu **yakalayamaz**: iki metin de aynı yanlış sayıyı taşır. Önlem, uyarlamadan önceki
zorunlu metin onayıdır; öğretmen fotoğrafla okunan metni yan yana görür ve düzeltir. Onaydan önce
dış API'ye hiçbir şey gitmez.

## Veri nereye gidiyor?
Fotoğraf okuma (OCR), öğrenci kayıtları ve BEP belgeleri bizim sunucumuzda kalır. Dış yapay zekâ
hizmetine yalnızca **onaylanan soru metni** (ondan üretilen yeni cümleler ve öğretmenin elle
düzelttiği cümleler dâhil) ile **en fazla kelime sayısı** gider. Öğrenci adı, sınıfı, BEP belgesi ve fotoğraf gitmez; tanı hiç sorulmaz. Özgün dosya
sunucuda en çok 24 saat durur. Ne gittiğini "Dışarı giden veri" panelinden aynen görebilirsiniz.

"Hiçbir veri dışarı çıkmıyor" veya "%100 KVKK uyumlu" **demiyoruz**: soru metni dışarı gider.
Soru metninde kalmış bir ad varsa öğretmen onu metin onayında görür. Gerçek okulda kullanmadan
önce veli rızası ve aydınlatma metni gibi hukuki adımlar gerekir.

Uygulamayı yalnızca öğretmen kullanır; öğrenci yalnızca basılı kâğıdı görür.

Demoda Google Gemini'nin **ücretsiz** katmanını kullanıyoruz. Bu katmanda Google gönderilen metni ve
yanıtı ürünlerini geliştirmek için kullanır ve insan inceleyiciler okuyabilir; giden şey yalnızca soru
metni olduğu için öğrenci bilgisi buna girmez. Gerçek okulda ücretli katman kullanılmalıdır: orada
istem ve yanıtlar ürün geliştirmede kullanılmaz. Kaynak:
[Gemini API Additional Terms](https://ai.google.dev/gemini-api/terms) (yürürlük 23 Mart 2026;
19 Aralık 2026'da okundu).

## Disleksili çocukla denediniz mi?
Hayır. Kısa cümle kuralları ve ayar önerisi eşikleri bir özel eğitim öğretmeniyle veya disleksili
öğrencilerle sınanmadı; ayar önerisi eşiklerinin pedagojik dayanağı yok. Yaptığımız iddia daha dar:
soru kısa cümlelere bölündüğünde **aynı soru olarak kaldığını** denetliyoruz. Okumaya etkisini
ölçmek sonraki adım.

## Sayılar ve kaynakları
| Sayı | Ne | Kaynak | Durum |
|---|---|---|---|
| ~385.000 | Genel okullardaki özel gereksinimli öğrenci | MEB ([Proje Genel Bakış](01-proje-genel-bakis.md)) | Alıntı; sunumdan önce asıl yayından bakılmalı |
| 4,5 saat | Öğretmenin haftalık ders hazırlığı (OECD ort. 7,4) | TALIS 2024 (aynı belge) | Alıntı; sunumdan önce asıl yayından bakılmalı |
| ~12 dk | Ders saati başına hazırlık | Bizim hesabımız (aynı belge) | Hesap |
| 25 dk > 3 dk | Kâğıt hazırlama süresi | Aynı belge | **Tahmin, ölçülmedi** |
| 19/20 yakalandı, 0/20 boşuna durdu | Bozma seti, `gemini-3.5-flash-lite` | [Ölçüm](olcum.md) | Ölçüldü (ilk ölçüm, tek koşu) |
| 20/20 yakalandı | Prompt düzeltmesinden sonra | [Ölçüm](olcum.md) | Ölçüldü; aynı set üzerinde düzeltildi, bağımsız sınama değil |
| 57-61 sn (hedef ≤ 20 sn) | 6 soru, 1 öğrenci, ücretsiz katman | [Ölçüm](olcum.md) | Ölçüldü; çoğu hız sınırı beklemesi |
