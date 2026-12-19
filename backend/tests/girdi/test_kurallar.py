"""sorular.py: tek satirlik metin kurallari ve dosya turu denetimi (saf; yazi tipi/OCR gerekmez)."""

from __future__ import annotations

import pytest

from app.girdi import okuyucu
from app.girdi import sorular as kural
from app.semalar import ApiHatasi


@pytest.mark.parametrize(
    ("metin", "no", "etiket", "kalan"),
    [
        ("1. 48 cevizi olan Ali", 1, "1.", "48 cevizi olan Ali"),
        ("12) Hangisi doğrudur?", 12, "12)", "Hangisi doğrudur?"),
        ("Soru 3: Kaç tane?", 3, "Soru 3:", "Kaç tane?"),
        ("SORU 4. Toplamı bulunuz.", 4, "SORU 4.", "Toplamı bulunuz."),
        ("2 ) Boşluklu numara", 2, "2 )", "Boşluklu numara"),
    ],
)
def test_numara_bulunur(metin, no, etiket, kalan):
    numara = kural.numara_bul(metin)
    assert numara is not None
    assert (numara.no, numara.etiket, numara.kalan) == (no, etiket, kalan)


@pytest.mark.parametrize("metin", ["1.5 kg elma", "Ali 3. sırada", "A) 12", "Sorular"])
def test_numara_degil(metin):
    assert kural.numara_bul(metin) is None


def test_soru_zinciri_basliktaki_sayiyi_atlar():
    # "3. Sınıf" basligi, sonra 1, 2, 3 numarali sorular.
    assert kural.soru_zinciri_sec([3, 1, 2, 3]) == [1, 2, 3]
    # OCR bir numarayi kacirdiysa (+2) zincir kopmaz.
    assert kural.soru_zinciri_sec([1, 2, 4, 5]) == [0, 1, 2, 3]
    assert kural.soru_zinciri_sec([]) == []


def test_siklar():
    assert kural.sik_mi("A) 25")
    assert kural.sik_mi("b. 12")
    assert not kural.sik_mi("Ali 5 elma aldı")
    assert kural.siklari_ayir("A) 12  B) 15 C) 33") == ["A) 12", "B) 15", "C) 33"]


@pytest.mark.parametrize(
    "metin",
    ["Ad Soyad: ..........", "ADI SOYADI:", "Okul: ____", "Sınıf: 3-A", "No:", "Öğrencinin Adı: ...", "SINIF"],
)
def test_kisisel_bilgi_satiri(metin):
    assert kural.kisisel_mi(metin)


@pytest.mark.parametrize("metin", ["Okula giden Ali 5 kalem aldı.", "Sınıfta 25 öğrenci var.", "Adım adım çözünüz"])
def test_soru_cumlesi_kisisel_sayilmaz(metin):
    assert not kural.kisisel_mi(metin)


def test_cevap_alani_ve_kesir():
    assert kural.cevap_alani_mi("Cevap: .......")
    assert kural.cevap_alani_mi("İşlem:")
    assert not kural.cevap_alani_mi("Cevabı bulunuz")
    assert kural.kesir_var_mi("3/4 ile 1/4")
    assert kural.kesir_var_mi("½ kilogram")
    assert not kural.kesir_var_mi("48 - 15")


def test_turkce_kucuk_harf():
    assert kural.turkce_kucuk("IŞIK İZMİR") == "ışık izmir"


def test_satir_birlestirme_tireyi_kaldirir():
    assert kural.satirlari_birlestir(["kardeşi-", "ne verdi", "  "]) == "kardeşine verdi"


def test_punto_tahmini():
    # 12 punto Arial'in kucuk harf yuksekligi ~ 0.52 em = 2.2 mm = 26 px (300 dpi).
    assert kural.punto_tahmini(26.5, 300) == pytest.approx(12, abs=0.5)


# --- Dosya turu ---------------------------------------------------------------------------

_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
_JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 20
_PDF = b"%PDF-1.7\n" + b"\x00" * 20


@pytest.mark.parametrize(
    ("ad", "icerik", "tur"),
    [("a.pdf", _PDF, "pdf"), ("a.PNG", _PNG, "png"), ("a.jpg", _JPG, "jpeg"), ("a.jpeg", _JPG, "jpeg"), ("a.png", _JPG, "jpeg"),
     ("a.docx", b"PK\x03\x04abc", "docx"), ("a.DOCX", b"PK\x03\x04abc", "docx")],
)
def test_dosya_turu_kabul(ad, icerik, tur):
    assert okuyucu.dosya_turunu_bul(ad, icerik) == tur


@pytest.mark.parametrize(
    ("ad", "icerik", "mesaj"),
    [
        ("odev.doc", b"PK\x03\x04abc", okuyucu.WORD_MESAJI),
        ("odev.odt", b"PK\x03\x04abc", okuyucu.WORD_MESAJI),
        ("odev", b"PK\x03\x04abc", okuyucu.WORD_MESAJI),
        ("odev.gif", b"GIF89a", okuyucu.TUR_MESAJI),
        ("sahte.pdf", _PNG, okuyucu.TUR_MESAJI),
        ("sahte.png", _PDF, okuyucu.TUR_MESAJI),
        ("sahte.jpg", b"<html>", okuyucu.TUR_MESAJI),
    ],
)
def test_dosya_turu_red_415(ad, icerik, mesaj):
    with pytest.raises(ApiHatasi) as hata:
        okuyucu.dosya_turunu_bul(ad, icerik)
    assert (hata.value.durum, hata.value.kod, hata.value.mesaj) == (415, "DOSYA_TURU", mesaj)


def test_word_mesaji_belgeye_uyar():
    assert "PDF olarak kaydedip yükleyin" in okuyucu.WORD_MESAJI


def test_bos_dosya_422():
    with pytest.raises(ApiHatasi) as hata:
        okuyucu.dosya_turunu_bul("a.pdf", b"")
    assert (hata.value.durum, hata.value.kod) == (422, "OKUNAMADI")


def test_boyut_siniri_413():
    okuyucu.boyutu_denetle(okuyucu.EN_FAZLA_BAYT)
    with pytest.raises(ApiHatasi) as hata:
        okuyucu.boyutu_denetle(okuyucu.EN_FAZLA_BAYT + 1)
    assert (hata.value.durum, hata.value.kod) == (413, "DOSYA_BUYUK")


@pytest.mark.parametrize(
    ("ocr", "duzgun"),
    [
        ("iki kuşun ağırlığı", "İki kuşun ağırlığı"),
        ("Ali gitti. iki elma aldı.", "Ali gitti. İki elma aldı."),
        ("MATEMATİK DERSi", "MATEMATİK DERSİ"),
        ("İKi iNEK", "İKİ İNEK"),
        ("Ali iki inek aldı.", "Ali iki inek aldı."),
    ],
)
def test_ocr_buyuk_noktali_i_duzeltmesi(ocr, duzgun):
    assert kural.ocr_buyuk_i_duzelt(ocr) == duzgun


# --- Cevabi metinden hesaplanamayan soru -----------------------------------------------------


@pytest.mark.parametrize(
    "metin",
    [
        "Aşağıdaki sütun grafiğinde bir kantinde satılan simit sayıları verilmiştir.",
        "Grafiğe göre en çok satılan ay ile en az satılan ay arasındaki fark kaçtır?",
        "Şekildeki üçgenlerin sayısı kaçtır?",
        "Aşağıdaki saatlerden biri sabah, diğeri öğleden sonrayı göstermektedir.",
        "Tabloya göre en kalabalık sınıf hangisidir?",
        "Boyalı kısmı sayı doğrusunda gösteriniz.",
        "Yukarıda üretim tarihi verilen sütün son kullanma tarihini bulunuz.",
        "ŞEKİLDEKİ kare sayısı kaçtır?",
        "Ali'nin yaşı ile ilgili: I. 8'den büyüktür. II. Çift sayıdır. III. 10'dan küçüktür. "
        "ifadelerinden hangileri doğrudur?",
        "I) 12 çift sayıdır II) 7 tek sayıdır. Hangileri doğrudur?",
    ],
)
def test_cevap_hesaplanamaz(metin):
    assert kural.cevap_hesaplanamaz_mi(metin) is True


@pytest.mark.parametrize(
    "metin",
    [
        "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?",
        "Artvin'den saat 14.15'te hareket eden otobüs 23.50'de varmıştır. Yolculuk kaç saat sürmüştür?",
        "Bir dikdörtgenin kısa kenarı 4 cm, uzun kenarı 9 cm'dir. Çevresi kaç cm'dir?",
        "I. sırada oturan Ali ile 3. sırada oturan Can arasında kaç sıra vardır?",
        "Tablet alan Ayşe 300 lira ödedi.",
    ],
)
def test_cevap_hesaplanabilir(metin):
    assert kural.cevap_hesaplanamaz_mi(metin) is False


@pytest.mark.parametrize(
    ("satir", "beklenen"),
    [("I. 8'den büyüktür.", True), ("II) Çift sayıdır.", True), ("  III - Tek.", True),
     ("IV. Dördüncü.", True), ("İlk soru", False), ("Işık 3 saniyede gelir.", False), ("1. Soru", False)],
)
def test_oncul_mu(satir, beklenen):
    assert kural.oncul_mu(satir) is beklenen
