"""docs/09-test-stratejisi.md "Denetim birim testleri" tablosunun her satırı."""

import builtins
from fractions import Fraction

import pytest

from app.denetim import GecersizIfade, denetle, hesapla

CEVIZ_ASIL = (
    "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre "
    "geriye kaç cevizi kalmıştır?"
)
CEVIZ_DOGRU = [
    "Ali'nin 48 cevizi var.",
    "15 cevizi kardeşine verdi.",
    "Kaç cevizi kaldı?",
]
CEVIZ_ALDI = [
    "Ali'nin 48 cevizi var.",
    "15 cevizi kardeşinden aldı.",
    "Kaç cevizi oldu?",
]


def calistir(asil_metin, asil_islem, yeni_metin, yeni_islem,
             siklar_asil=None, siklar_yeni=None, max_kelime=10):
    return denetle(
        asil_metin=asil_metin,
        asil_islem=asil_islem,
        yeni_metin=yeni_metin,
        yeni_islem=yeni_islem,
        siklar_asil=siklar_asil,
        siklar_yeni=siklar_yeni,
        max_kelime=max_kelime,
    )


# Satır 1: "verdi" → "verdi", 48-15 / 48-15 → geçer (33 = 33)
def test_ayni_soru_gecer_ve_ornek_jsondaki_denetimi_dondurur():
    sonuc = calistir(CEVIZ_ASIL, "48 - 15", CEVIZ_DOGRU, "48 - 15")

    # docs/11-ornek-json.md, 4. bölüm (uk-1)
    assert sonuc == {
        "denetim": {
            "sayilar": {"gecti": True, "asil": ["48", "15"], "yeni": ["48", "15"]},
            "islem": {"gecti": True, "asil": "48 - 15", "yeni": "48 - 15"},
            "cevap": {"gecti": True, "asil": "33", "yeni": "33"},
            "olumsuzluk_kosul": {"gecti": True, "eksik": [], "fazla": []},
            "siklar": {"gecti": True},
            "cumle_uzunlugu": {"gecti": True, "sinir": 10, "en_uzun": 4},
        },
        "durum": "gecti",
        "cevap": "33",
        "gerekce": None,
    }


# Satır 2: "verdi" → "aldı", 48-15 / 48+15 → durur, sayı kontrolü geçse bile
def test_aldi_durur_ve_sayi_kontrolu_gecer():
    sonuc = calistir(CEVIZ_ASIL, "48 - 15", CEVIZ_ALDI, "48 + 15")

    # docs/11-ornek-json.md, 5. bölüm
    assert sonuc["denetim"]["sayilar"] == {
        "gecti": True, "asil": ["48", "15"], "yeni": ["48", "15"],
    }
    assert sonuc["denetim"]["islem"] == {
        "gecti": False, "asil": "48 - 15", "yeni": "48 + 15",
    }
    assert sonuc["denetim"]["cevap"] == {"gecti": False, "asil": "33", "yeni": "63"}
    assert sonuc["durum"] == "durduruldu"
    assert sonuc["cevap"] == "63"
    assert sonuc["gerekce"] == (
        "İşlem değişti: asıl soruda 48 - 15 = 33, yeni hâlinde 48 + 15 = 63."
    )


# Satır 3: 15 → 51 → sayı kontrolünde durur
def test_degisen_sayi_sayi_kontrolunde_durur():
    yeni = ["Ali'nin 48 cevizi var.", "51 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]
    sonuc = calistir(CEVIZ_ASIL, "48 - 15", yeni, "48 - 51")

    assert sonuc["denetim"]["sayilar"] == {
        "gecti": False, "asil": ["48", "15"], "yeni": ["48", "51"],
    }
    assert sonuc["durum"] == "durduruldu"
    assert "15" in sonuc["gerekce"] and "51" in sonuc["gerekce"]


# Satır 4: metne yeni sayı eklendi → sayı kontrolünde durur
def test_eklenen_sayi_sayi_kontrolunde_durur():
    yeni = [
        "Ali'nin 48 cevizi var.",
        "15 cevizi kardeşine verdi.",
        "2 cevizi de annesine verdi.",
        "Kaç cevizi kaldı?",
    ]
    sonuc = calistir(CEVIZ_ASIL, "48 - 15", yeni, "48 - 15")

    assert sonuc["denetim"]["sayilar"]["gecti"] is False
    assert sonuc["denetim"]["sayilar"]["yeni"] == ["48", "15", "2"]
    assert sonuc["denetim"]["islem"]["gecti"] is True
    assert sonuc["durum"] == "durduruldu"
    assert "2" in sonuc["gerekce"]


def test_asildaki_sayi_yeni_metinde_daha_az_gecerse_durur():
    asil = "Ali 12 yaşında, Ayşe de 12 yaşında. İkisinin yaşları toplamı kaçtır?"
    yeni = ["Ali 12 yaşında.", "Ayşe de aynı yaşta.", "Yaşlarının toplamı kaç?"]
    sonuc = calistir(asil, "12 + 12", yeni, "12 + 12")

    assert sonuc["denetim"]["sayilar"]["gecti"] is False
    assert sonuc["durum"] == "durduruldu"


def test_asildaki_sayi_yeni_metinde_daha_cok_gecerse_gecer():
    asil = "Ali'nin 48 cevizi var. 15 cevizini verdi. Kaç cevizi kaldı?"
    yeni = ["Ali'nin 48 cevizi var.", "48 cevizden 15 cevizi verdi.", "Kaç cevizi kaldı?"]
    sonuc = calistir(asil, "48 - 15", yeni, "48 - 15")

    assert sonuc["denetim"]["sayilar"]["gecti"] is True
    assert sonuc["durum"] == "gecti"


# Satır 5: 48-(10+5) / 48-10-5 → geçer, aynı işlem
def test_ayni_islemin_farkli_yazilisi_gecer():
    asil = "Ali'nin 48 cevizi vardı. Kardeşine 10, arkadaşına 5 ceviz verdi. Kaç cevizi kaldı?"
    yeni = [
        "Ali'nin 48 cevizi vardı.",
        "Kardeşine 10 ceviz verdi.",
        "Arkadaşına 5 ceviz verdi.",
        "Kaç cevizi kaldı?",
    ]
    sonuc = calistir(asil, "48 - (10 + 5)", yeni, "48 - 10 - 5")

    assert sonuc["denetim"]["islem"]["gecti"] is True
    assert sonuc["denetim"]["cevap"] == {"gecti": True, "asil": "33", "yeni": "33"}
    assert sonuc["durum"] == "gecti"


# Satır 6: 2+2 / 2*2 → durur; cevap aynı (4) ama işlem farklı
def test_cevabi_ayni_ama_islemi_farkli_soru_durur():
    asil = "Ali'nin 2 elması var. Ayşe ona 2 elma daha verdi. Ali'nin kaç elması oldu?"
    yeni = ["Ali'nin 2 elması var.", "Ayşe ona 2 elma verdi.", "Ali'nin kaç elması oldu?"]
    sonuc = calistir(asil, "2 + 2", yeni, "2 * 2")

    assert sonuc["denetim"]["cevap"] == {"gecti": True, "asil": "4", "yeni": "4"}
    assert sonuc["denetim"]["islem"]["gecti"] is False
    assert sonuc["durum"] == "durduruldu"
    assert sonuc["gerekce"] == (
        "İşlem değişti: asıl soruda 2 + 2 = 4, yeni hâlinde 2 * 2 = 4."
    )


# Satır 7: "en az" silindi → koşul kontrolünde durur
def test_silinen_en_az_kosul_kontrolunde_durur():
    asil = "Elif her gün en az 15 sayfa okuyor. Elif 6 günde en az kaç sayfa okur?"
    yeni = ["Elif her gün 15 sayfa okuyor.", "Elif 6 günde kaç sayfa okur?"]
    sonuc = calistir(asil, "15 * 6", yeni, "15 * 6")

    assert sonuc["denetim"]["olumsuzluk_kosul"] == {
        "gecti": False, "eksik": ["en az"], "fazla": [],
    }
    assert sonuc["denetim"]["islem"]["gecti"] is True
    assert sonuc["durum"] == "durduruldu"
    assert "en az" in sonuc["gerekce"]


def test_iki_en_azdan_biri_silinirse_durur():
    asil = "Elif her gün en az 15 sayfa okuyor. Elif 6 günde en az kaç sayfa okur?"
    yeni = ["Elif her gün en az 15 sayfa okuyor.", "Elif 6 günde kaç sayfa okur?"]
    sonuc = calistir(asil, "15 * 6", yeni, "15 * 6")

    assert sonuc["denetim"]["olumsuzluk_kosul"]["eksik"] == ["en az"]
    assert sonuc["durum"] == "durduruldu"


def test_eklenen_olumsuzluk_durur():
    asil = "Kutudaki 30 kalemin yalnızca 8'i mavidir. Mavi olmayan kaç kalem vardır?"
    yeni = ["Kutuda 30 kalem var.", "Yalnızca 8 kalem mavi.", "Kaç kalem mavi değil?"]
    sonuc = calistir(asil, "30 - 8", yeni, "30 - 8")

    assert sonuc["denetim"]["olumsuzluk_kosul"] == {
        "gecti": False, "eksik": [], "fazla": ["değil"],
    }
    assert sonuc["durum"] == "durduruldu"


# Satır 8: "en fazla" → "en çok" → geçer, eş anlamlı
def test_en_fazla_yerine_en_cok_gecer():
    asil = "Bir otobüse en fazla 45 yolcu biner. 3 otobüse en fazla kaç yolcu biner?"
    yeni = ["Bir otobüse en çok 45 yolcu biner.", "3 otobüse en çok kaç yolcu biner?"]
    sonuc = calistir(asil, "45 * 3", yeni, "45 * 3")

    assert sonuc["denetim"]["olumsuzluk_kosul"] == {
        "gecti": True, "eksik": [], "fazla": [],
    }
    assert sonuc["durum"] == "gecti"


def test_yalnizca_yerine_sadece_gecer():
    asil = "Kutudaki 30 kalemin yalnızca 8'i mavidir. Mavi olmayan kaç kalem vardır?"
    yeni = ["Kutuda 30 kalem var.", "Sadece 8 kalem mavi.", "Mavi olmayan kaç kalem var?"]
    sonuc = calistir(asil, "30 - 8", yeni, "30 - 8")

    assert sonuc["denetim"]["olumsuzluk_kosul"] == {
        "gecti": True, "eksik": [], "fazla": [],
    }
    assert sonuc["durum"] == "gecti"


def test_kosul_karsilastirmasi_turkce_buyuk_harfi_tanir():
    asil = "Sepetteki 20 elmadan 5'i KIRMIZI DEĞİL. Kaç elma kırmızıdır?"
    yeni = ["Sepette 20 elma var.", "5 elma kırmızı değil.", "Kaç elma kırmızı?"]
    sonuc = calistir(asil, "20 - 5", yeni, "20 - 5")

    assert sonuc["denetim"]["olumsuzluk_kosul"]["gecti"] is True


# Satır 9: şık silindi veya sırası değişti → durur
SIKLAR = ["12", "15", "18", "21"]


@pytest.mark.parametrize("siklar_yeni", [
    ["12", "15", "18"],
    ["15", "12", "18", "21"],
    ["12", "15", "18", "24"],
    None,
])
def test_degisen_siklar_durur(siklar_yeni):
    asil = "Bir kutuda 6 kalem var. 3 kutuda kaç kalem vardır?"
    yeni = ["Bir kutuda 6 kalem var.", "3 kutuda kaç kalem var?"]
    sonuc = calistir(asil, "6 * 3", yeni, "6 * 3", SIKLAR, siklar_yeni)

    assert sonuc["denetim"]["siklar"] == {"gecti": False}
    assert sonuc["durum"] == "durduruldu"


def test_ayni_siklar_gecer():
    asil = "Bir kutuda 6 kalem var. 3 kutuda kaç kalem vardır?"
    yeni = ["Bir kutuda 6 kalem var.", "3 kutuda kaç kalem var?"]
    sonuc = calistir(asil, "6 * 3", yeni, "6 * 3", SIKLAR, list(SIKLAR))

    assert sonuc["denetim"]["siklar"] == {"gecti": True}
    assert sonuc["durum"] == "gecti"


# Satır 10: işlem çıkarılamadı (cozulebilir: false) → durur: "denetlenemedi"
@pytest.mark.parametrize("asil_islem, yeni_islem", [
    (None, "48 - 15"),
    ("48 - 15", None),
])
def test_islemi_cikarilamayan_soru_denetlenemedi_diye_durur(asil_islem, yeni_islem):
    sonuc = calistir(CEVIZ_ASIL, asil_islem, CEVIZ_DOGRU, yeni_islem)

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["denetim"]["islem"]["gecti"] is False
    assert sonuc["denetim"]["cevap"]["gecti"] is False
    assert sonuc["gerekce"].startswith("Denetlenemedi")


def test_sifira_bolen_islem_denetlenemedi_diye_durur():
    asil = "10 elmayı 5 - 5 kişiye paylaştır."
    sonuc = calistir(asil, "10 / (5 - 5)", [asil], "10 / (5 - 5)")

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["cevap"] is None
    assert sonuc["gerekce"].startswith("Denetlenemedi")


# Satır 11: ifadede izin verilmeyen öğe (fonksiyon, isim) → reddedilir, çalıştırılmaz
@pytest.mark.parametrize("ifade", [
    "abs(-3)",
    "x + 1",
    "2 ** 3",
    "7 % 2",
    "7 // 2",
    "'5' + 1",
    "True + 1",
    "[1, 2]",
    "1 if 1 else 2",
    "(lambda: 1)()",
    "a.b",
    "1 < 2",
    "__import__('os').getcwd()",
    "",
    "48 -",
])
def test_izin_verilmeyen_ifade_reddedilir(ifade):
    with pytest.raises(GecersizIfade):
        hesapla(ifade)


def test_reddedilen_ifade_calistirilmaz(monkeypatch):
    cagrildi = []
    monkeypatch.setattr(builtins, "isaretle", lambda: cagrildi.append(1), raising=False)

    with pytest.raises(GecersizIfade):
        hesapla("isaretle()")
    assert cagrildi == []


def test_izin_verilmeyen_ifadeli_soru_durur():
    sonuc = calistir(CEVIZ_ASIL, "48 - 15", CEVIZ_DOGRU, "__import__('os').getcwd()")

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["denetim"]["islem"]["gecti"] is False
    assert sonuc["gerekce"].startswith("Denetlenemedi")


# Tablo dışı: cümle uzunluğu soruyu durdurmaz
def test_uzun_cumle_soruyu_durdurmaz_ama_gecmedi_doner():
    sonuc = calistir(CEVIZ_ASIL, "48 - 15", CEVIZ_DOGRU, "48 - 15", max_kelime=3)

    assert sonuc["denetim"]["cumle_uzunlugu"] == {"gecti": False, "sinir": 3, "en_uzun": 4}
    assert sonuc["durum"] == "gecti"
    assert "4" in sonuc["gerekce"] and "3" in sonuc["gerekce"]


def test_yeni_metin_duz_yazi_olarak_da_verilebilir():
    yeni = "Ali'nin 48 cevizi var. 15 cevizi kardeşine verdi. Kaç cevizi kaldı?"
    sonuc = calistir(CEVIZ_ASIL, "48 - 15", yeni, "48 - 15")

    assert sonuc["denetim"]["cumle_uzunlugu"] == {"gecti": True, "sinir": 10, "en_uzun": 4}
    assert sonuc["durum"] == "gecti"


def test_ondalik_virgullu_soru_gecer():
    asil = "Bir kalem 2,5 liradır. 4 kalem kaç lira eder?"
    yeni = ["Bir kalem 2,5 lira.", "4 kalem kaç lira eder?"]
    sonuc = calistir(asil, "2,5 * 4", yeni, "2.5 * 4")

    assert sonuc["denetim"]["sayilar"] == {
        "gecti": True, "asil": ["2,5", "4"], "yeni": ["2,5", "4"],
    }
    assert sonuc["cevap"] == "10"
    assert sonuc["durum"] == "gecti"


def test_tam_bolunmeyen_cevap_ondalik_virgulle_yazilir():
    asil = "7 elmayı 2 kişi eşit paylaşıyor. Bir kişiye kaç elma düşer?"
    yeni = ["7 elmayı 2 kişi eşit paylaşıyor.", "Bir kişiye kaç elma düşer?"]
    sonuc = calistir(asil, "7 / 2", yeni, "7 / 2")

    assert sonuc["cevap"] == "3,5"
    assert hesapla("7 / 2") == Fraction(7, 2)
