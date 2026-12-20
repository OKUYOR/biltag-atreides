"""#58: cevabı görsele bağlı soruda işlem/cevap yerine metnin korunduğu denetlenir."""

import pytest

from app.denetim import denetle
from app.denetim.kontrol import HESAPLANMADI_NOTU
from app.denetim.metin import GONDERME_ADLARI, YON_SOZLERI, gonderme_sozleri
from app.girdi.sorular import GORSEL_SOZLERI

GRAFIK = (
    "Aşağıdaki sütun grafiğinde bir kantinde aylara göre satılan simit sayıları verilmiştir. "
    "En çok satılan ay ile en az satılan ay arasındaki fark kaçtır?"
)
ONCUL = "Buna göre I. 8 çifttir II. 9 tektir III. 4 tektir ifadelerinden hangileri doğrudur?"


def _denetle(asil, yeni, **kw):
    return denetle(asil, None, yeni, None, None, None, 10, hesaplanamaz=True, **kw)


def test_grafikli_dogru_uyarlama_gecer_ve_cevabin_hesaplanmadigini_soyler():
    sonuc = _denetle(GRAFIK, ["Grafikte simit satışları var.", "En çok ve en az satılan ay farkı kaç?"])

    assert sonuc["durum"] == "gecti"
    assert sonuc["gerekce"] == HESAPLANMADI_NOTU
    assert sonuc["cevap"] is None
    d = sonuc["denetim"]
    assert d["islem"] == {"gecti": True, "asil": None, "yeni": None, "hesaplanmadi": True}
    assert d["cevap"] == {"gecti": True, "asil": None, "yeni": None, "hesaplanmadi": True}
    assert d["gonderme"] == {"gecti": True, "eksik": [], "asil_oncul": [], "yeni_oncul": []}


def test_grafik_sozu_silinen_uyarlama_durur():
    sonuc = _denetle(GRAFIK, ["Bir kantinde simit satılıyor.", "En çok ve en az satılan ay farkı kaç?"])

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["gerekce"] == 'Asıl metinde "grafik" geçiyor, yenisinde yok.'
    assert sonuc["denetim"]["gonderme"]["eksik"] == ["grafik"]


def test_oncul_eksik_uyarlama_durur():
    sonuc = _denetle(ONCUL, ["Hangileri doğru?", "I. 8 çifttir.", "II. 9 tektir."])

    assert sonuc["durum"] == "durduruldu"
    assert "Öncüller değişti: asıl soruda I, II, III; yeni hâlinde I, II." in sonuc["gerekce"]


def test_oncul_sirasi_degisen_uyarlama_durur():
    sonuc = _denetle(ONCUL, ["Hangileri doğru?", "II. 9 tektir.", "I. 8 çifttir.", "III. 4 tektir."])

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["denetim"]["gonderme"]["yeni_oncul"] == ["II", "I", "III"]


def test_oncullu_dogru_uyarlama_gecer():
    sonuc = _denetle(ONCUL, ["I. 8 çifttir.", "II. 9 tektir.", "III. 4 tektir.", "Hangileri doğru?"])
    assert sonuc["durum"] == "gecti"


def test_sayisi_degisen_gorsel_soru_yine_durur():
    asil = "Aşağıdaki saatlerden biri 7.30'u göstermektedir. Hangisi sabahtır?"
    sonuc = _denetle(asil, ["Saatlere bak.", "Biri 8.30'u gösteriyor.", "Hangisi sabah?"])

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["gerekce"].startswith("Sayılar değişti")


def test_saat_sozu_silinirse_durur():
    asil = "Aşağıdaki saatlerden biri sabah, diğeri öğleden sonrayı göstermektedir."
    assert _denetle(asil, ["Biri sabahı gösteriyor.", "Diğeri öğleden sonrayı gösteriyor."])["durum"] == "durduruldu"


def test_olumsuzluk_silinen_gorsel_soru_durur():
    asil = "Aşağıdaki şekilde boyalı olmayan kısım kaçtır? Boyalı kısım değildir."
    sonuc = _denetle(asil, ["Şekle bak.", "Boyalı olmayan kısım kaç?"])
    assert sonuc["durum"] == "durduruldu"
    assert sonuc["denetim"]["olumsuzluk_kosul"]["eksik"] == ["değil"]


def test_yalnizca_yon_sozu_varsa_herhangi_bir_gonderme_yeter():
    asil = "Aşağıda verilen çarpma ve bölme işlemlerini yapınız."
    assert _denetle(asil, ["Aşağıdaki işlemleri yap."])["durum"] == "gecti"
    assert _denetle(asil, ["Şekildeki işlemleri yap."])["durum"] == "gecti"
    sonuc = _denetle(asil, ["Çarpma ve bölme işlemlerini yap."])
    assert sonuc["durum"] == "durduruldu"
    assert sonuc["denetim"]["gonderme"]["eksik"] == ["aşağıdaki"]


def test_verilen_islem_yok_sayilir_ve_karsilastirilmaz():
    sonuc = denetle(GRAFIK, "350 - 125", ["Grafiğe bak.", "En çok ve en az satılan ay farkı kaç?"],
                    "1 + 1", None, None, 10, hesaplanamaz=True)
    assert sonuc["durum"] == "gecti"
    assert sonuc["denetim"]["islem"]["asil"] is None


def test_bayraksiz_denetim_eskisi_gibidir_gonderme_alani_yoktur():
    sonuc = denetle(GRAFIK, None, ["Grafiğe bak.", "Fark kaç?"], None, None, None, 10)
    assert sonuc["durum"] == "durduruldu"
    assert "gonderme" not in sonuc["denetim"]
    assert "hesaplanmadi" not in sonuc["denetim"]["islem"]


@pytest.mark.parametrize("kok", [k for k in GORSEL_SOZLERI if not k.startswith(YON_SOZLERI)])
def test_girdinin_her_gorsel_koku_bir_gonderme_adina_karsilik_gelir(kok):
    assert any(kok in kokler for kokler in GONDERME_ADLARI.values())


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("Grafiğe göre", ["grafik"]),
        ("Şekle bakınız, tablodaki", ["şekil", "tablo"]),
        ("Resme göre", ["resim"]),
        ("Sayı doğrusunda gösteriniz", ["sayı doğrusu"]),
        ("Yukarıda verilen", ["aşağıdaki"]),
        ("Ali 15 ceviz aldı.", []),
        ("Fotoğrafını çekti.", []),
    ],
)
def test_gonderme_sozleri(metin, beklenen):
    assert gonderme_sozleri(metin) == beklenen
