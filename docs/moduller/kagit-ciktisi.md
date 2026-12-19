# Kâğıt Çıktısı

**Amaç:** Öğretmenin kendi kâğıdını, yalnızca soru metinleri değişmiş olarak basmak. Gereksinimler: FR-40 … FR-43, FR-45. Word çıktısı: FR-16.

## İlke
Kâğıdı biz tasarlamayız. Sınıf özgün kâğıdı kullanır; öğrenci aynı kâğıdın soru metinleri uyarlanmış hâlini alır.

## PDF nasıl kurulur
1. Özgün sayfanın ölçüsünde (`genislik_mm`, `yukseklik_mm`) boş bir sayfa açılır.
2. `koru` parçaları özgün görüntüden kesilip yerine konur.
3. `soru` parçasının yerine soru numarası ve yeni cümleler gerçek yazı olarak yazılır. "Değiştirme" denen veya asıl hâli kullanılan soru özgün görüntüsüyle kalır.
4. Alt köşeye küçük □ ve sıra numarası konur. Öğrenci adı **basılmaz**.

## Kayma kuralı
Yeni metin uzunsa parça uzar; kısaysa özgün boyunda kalır, alttakiler yukarı kaymaz. Her parçanın yeni yeri, üstünde kalan ve **yatayda çakıştığı** parçalara göre bulunur; özgün aradaki boşluk korunur, çünkü çocuk orada işlem yapar.
- Diğer sütun kıpırdamaz.
- Sorunun yanında, aynı sütunda duran resim sorunun üst kenarına bağlıdır: kendi sorusu uzayınca kıpırdamaz; sorusu aşağı itilince onunla iner, ek sayfaya onunla birlikte geçer.
- `sabit` parça yerinde kalır; içerik onun üstünde biter.
- Sayfaya sığmayan parça ve altındakiler ek sayfaya geçer. Ek sayfa, taştığı sayfanın hemen ardına girer; içerik üstten 10 mm'de başlar, `sabit` parçalar tekrarlanmaz, □ her sayfada bulunur.
- Bir soru birden çok `soru` parçasına bölünmüşse yeni metnin tamamı ilk parçaya yazılır, diğerlerinin yeri boş kalır. İlk parça, `parcalar` listesinde önce gelendir.
- En alttaki sorunun altında özgün boşluk, en çok 30 mm, işlem yeri olarak korunur; yer kalmazsa soru ek sayfaya geçer.
- Hiçbir parça kırpılmaz, küçültülmez, üst üste binmez. Bir parça boş sayfaya bile sığmıyorsa açık hata verilir.

## Yeni metnin görünümü
İngiliz Disleksi Derneği rehberi temel alınır: Arial (ölçüleri uyumlu Liberation Sans), 1,5 satır aralığı, sola yaslı, her satırda tek cümle. Punto, öğrencinin ayarı (en az 14) ile özgün puntonun büyüğüdür.

## Aynılığı bozan durumlar
- Özgün kâğıt küçük puntoluysa veya farklı yazı tipindeyse değişen sorular yakından belli olur ve kâğıt uzayabilir.
- Renkli hece, OpenDyslexic, 16 punto veya farklı yazı tipi seçilirse uyarı gösterilir.

## Kural
Durdurulmuş veya onaysız soru varken çıktı alınamaz; kontrol sunucudadır (`/baski` ve `/word` 409 döner).

## Test
ş ğ İ ı × ÷ harfleri, kayma kuralı (yan resim, iki sütun, sabit alt bilgi, taşma), değişmeyen parçaların aynılığı, siyah beyaz yazıcı, 2 metre denemesi.
