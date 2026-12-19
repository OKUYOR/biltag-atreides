# Ölçüm

Bozma seti ölçümü (`deneme/sorular.json`, `deneme/bozuk.json`; [Test Stratejisi](09-test-stratejisi.md)).
Sunumda yalnızca burada yazan, gerçek modelle ölçülmüş sayılar söylenir.

**Durum (19 Aralık 2026): `gemini-3.5-flash-lite`, ücretsiz katman, 20 soru.**

| Ölçü | İlk ölçüm | Prompt düzeltmesinden sonra |
|---|---|---|
| Yakalanan bozuk soru | 19/20 | 20/20 |
| Boşuna durdurulan doğru soru | 0/20 | 0/20 |
| 6 soruluk sayfa, 1 öğrenci | 57 sn (43 sn'si hız sınırı beklemesi) | 61 sn (48 sn'si hız sınırı beklemesi) |

Sayıları söylerken:
- İkinci sütundaki düzeltme, ilk ölçümde kaçan soruya (s08) bakılarak **aynı set üzerinde** yapıldı.
  20/20 bağımsız bir sınama değildir; bağımsız sayı ilk ölçümdür.
- Her iki sütun tek koşudur; model başka koşuda başka yanıt verebilir.
- Uyarlamalar elle yazılıdır: ölçülen şey denetimdir, modelin yazdığı cümlelerin niteliği değil.
- Sayfa süresi hedefi (≤ 20 sn, NFR-02) ücretsiz katmanda **tutmuyor**: dakikada 15 istek sınırı var,
  6 soruluk sayfa 24 istek yapıyor. Ücretli katmanda süre ölçülmedi.
- Sınır aşılınca bekleyip yeniden deneme eklenmeden yapılan ilk deneme geçersizdir (29 denetim 429
  aldı); sonucu buraya yazılmadı.

Komut sonucu tarih, model ve soru sayısıyla bu dosyanın sonuna ekler:

```
python deneme/olc.py --yaz --not "açıklama"
```

Prompt değiştirilirse komut yeniden çalıştırılır; önceki bölüm silinmez, iki sayı yan yana kalır.

## Demo kaydı (internet kesilirse)
Kayıt isteğin birebir metnine bağlıdır: fotoğraftan okunan metin, öğrenci ayarları veya elle yazılan
cümle bir harf farklıysa yanıt bulunmaz. Bu yüzden kayıt demo kâğıdıyla, arayüzden yapılır.

1. `.env`: Docker için `LLM_KAYIT_DOSYASI=/veri/llm_kayit.json`, Docker'sız çalıştırmada bilgisayardaki
   tam bir dosya yolu.
2. Arka ucu yeniden oluştur (`docker compose up -d --force-recreate backend`).
3. İnternet açıkken demoyu bir kez baştan sona yap: aynı fotoğraf, aynı iki öğrenci ve ayarları,
   aynı "aldı" düzeltmesi.
4. `.env`: `LLM_SAGLAYICI=kayit`, sonra arka ucu yeniden oluştur.
5. Demoyu tekrarla: ekranda "kayıttan oynatılıyor" görünmeli, "giden veri"ye yeni satır eklenmemeli.

Kaydedilmemiş bir istekte soru gerekçesiyle durdurulur; elle düzeltme ve yeniden üretim 502 verir.
Canlıya dönmek için `LLM_SAGLAYICI` eski değerine alınır ve `LLM_KAYIT_DOSYASI` boşaltılır; yoksa
sonraki yanıtlar kaydın üstüne yazılır.

## Sayılar nasıl okunur
- **Yakalanan:** bozuk uyarlamada kod gerçek bir fark gördü (sayı, işlem, cevap, koşul veya şık).
- **Denetlenemediği için duran:** model işlem çıkaramadı veya yanıt gelmedi. Soru yine durur ama
  bu bir yakalama sayılmaz.
- **Boşuna durdurulan:** elle yazılmış doğru uyarlama durdu.
- İşlemler elle yazılan değil, modelin çıkardığı işlemlerdir.
- Bu set 20 soru çiftidir ve elle yazılmıştır; "hiç hata kaçmaz" sonucu çıkarılamaz.

## 2026-12-19, gemini-3.5-flash-lite: ilk ölçüm

Sağlayıcı `gemini`, model `gemini-3.5-flash-lite`. 20 soru; her biri için 1 doğru ve 1 bozuk uyarlama.

| Ölçü | Sonuç |
|---|---|
| Yakalanan bozuk soru (kodun gördüğü fark) | 19/20 (%95) |
| Denetlenemediği için duran bozuk soru | 0/20 (%0) |
| Kaçan bozuk soru | 1/20 (%5) |
| Boşuna durdurulan doğru soru | 0/20 (%0) |
| … fark sanıldığı için | 0 |
| … denetlenemediği için | 0 |

| Bozulma türü | adet | fark görüldü | denetlenemedi | kaçtı | yakalayan denetim |
|---|---|---|---|---|---|
| hedef | 5 | 4 | 0 | 1 | cevap, islem |
| kosul | 5 | 5 | 0 | 0 | cevap, islem, olumsuzluk_kosul |
| sayi | 5 | 5 | 0 | 0 | cevap, islem, sayilar |
| yon | 5 | 5 | 0 | 0 | cevap, islem |

| Modelin çıkardığı işlem | elle yazılanla aynı |
|---|---|
| Asıl metin | 20/20 (%100) |
| Doğru uyarlama | 20/20 (%100) |
| Bozuk uyarlama | 19/20 (%95) |

Zaman aşımı veya geçersiz yanıt etkileyen denetim: 0.
Süre, bir denetim (işlem çağrısı ve kod): ortalama 0.63 sn, en uzun 1.22 sn.
Süre, 6 soruluk sayfa, 1 öğrenci, 1 eş zamanlı çağrı: 57.0 sn (hedef ≤ 20 sn, NFR-02). Denetimden geçen: 6/6, yeniden üretim: 0. Bu sürenin 43 sn'si hız sınırı beklemesi.
Hız sınırı beklemesi (denetim sürelerine katılmadı): 156 sn.

Beklenenden farklı sonuçlar:

- s08 bozuk (hedef): geçti. model işlemi: 96 / 8

## 2026-12-19, gemini-3.5-flash-lite: işlem promptuna 'sorulan değeri ver' kuralı eklendikten sonra

Sağlayıcı `gemini`, model `gemini-3.5-flash-lite`. 20 soru; her biri için 1 doğru ve 1 bozuk uyarlama.

| Ölçü | Sonuç |
|---|---|
| Yakalanan bozuk soru (kodun gördüğü fark) | 20/20 (%100) |
| Denetlenemediği için duran bozuk soru | 0/20 (%0) |
| Kaçan bozuk soru | 0/20 (%0) |
| Boşuna durdurulan doğru soru | 0/20 (%0) |
| … fark sanıldığı için | 0 |
| … denetlenemediği için | 0 |

| Bozulma türü | adet | fark görüldü | denetlenemedi | kaçtı | yakalayan denetim |
|---|---|---|---|---|---|
| hedef | 5 | 5 | 0 | 0 | cevap, islem |
| kosul | 5 | 5 | 0 | 0 | cevap, islem, olumsuzluk_kosul |
| sayi | 5 | 5 | 0 | 0 | cevap, islem, sayilar |
| yon | 5 | 5 | 0 | 0 | cevap, islem |

| Modelin çıkardığı işlem | elle yazılanla aynı |
|---|---|
| Asıl metin | 20/20 (%100) |
| Doğru uyarlama | 20/20 (%100) |
| Bozuk uyarlama | 19/20 (%95) |

Zaman aşımı veya geçersiz yanıt etkileyen denetim: 0.
Süre, bir denetim (işlem çağrısı ve kod): ortalama 0.55 sn, en uzun 0.97 sn.
Süre, 6 soruluk sayfa, 1 öğrenci, 1 eş zamanlı çağrı: 61.3 sn (hedef ≤ 20 sn, NFR-02). Denetimden geçen: 6/6, yeniden üretim: 0. Bu sürenin 48 sn'si hız sınırı beklemesi.
Hız sınırı beklemesi (denetim sürelerine katılmadı): 186 sn.
