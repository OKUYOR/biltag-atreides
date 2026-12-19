# Ölçüm

Bozma seti ölçümü (`deneme/sorular.json`, `deneme/bozuk.json`; [Test Stratejisi](09-test-stratejisi.md)).
Sunumda yalnızca burada yazan, gerçek modelle ölçülmüş sayılar söylenir.

**Durum: gerçek modelle henüz ölçülmedi.** LLM sağlayıcısı ve anahtarı `.env` dosyasında olmadan
sayı üretilemez. Aşağıdaki komut sonucu tarih, model ve soru sayısıyla bu dosyanın sonuna ekler:

```
python deneme/olc.py --yaz --not "ilk ölçüm"
```

Prompt değiştirilirse aynı komut yeniden çalıştırılır; önceki bölüm silinmez, iki sayı yan yana kalır.

## Sayılar nasıl okunur
- **Yakalanan:** bozuk uyarlamada kod gerçek bir fark gördü (sayı, işlem, cevap, koşul veya şık).
- **Denetlenemediği için duran:** model işlem çıkaramadı veya yanıt gelmedi. Soru yine durur ama
  bu bir yakalama sayılmaz.
- **Boşuna durdurulan:** elle yazılmış doğru uyarlama durdu.
- İşlemler elle yazılan değil, modelin çıkardığı işlemlerdir.
- Bu set 20 soru çiftidir ve elle yazılmıştır; "hiç hata kaçmaz" sonucu çıkarılamaz.
