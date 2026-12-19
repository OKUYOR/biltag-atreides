# Öğrenci Kaydı

**Amaç:** Kâğıdı kişiye özel yapacak ayarları sunucuda tutmak. Gereksinimler: FR-01 … FR-06.

## Kayıttaki bilgiler
| Bilgi | Zorunlu | Dış API'ye |
|---|---|---|
| Ad, sınıf | Evet | Gitmez |
| Uyarlama ayarları | Evet, varsayılanlı | Yalnızca `max_kelime` |
| BEP belgesi (.pdf, .docx) | Hayır | Gitmez |

## Akış
Öğrenci ekle → istenirse BEP belgesi eklenir (PDF ise yeni sekmede görüntülenebilir) → öğretmen BEP'e bakarak ayar formunu doldurur ([UI-UX Rehberi](../05-ui-ux-rehberi.md)) → kâğıt yüklerken öğrenciler işaretlenir.

## Kurallar
- Formda tanı **sorulmaz**. Profil adı "okuma desteği"dir.
- Sistem BEP belgesini açıp yorumlamaz; yalnızca saklar ve sahibine geri verir.
- Belge şifreli dosyadır; öğrenci silinince dosya da silinir.
- Gelişim grafiği, not veya geçmiş tutulmaz.

## Test
Sahiplik (404), silmede dosyanın da gitmesi, varsayılan ayarlar.
