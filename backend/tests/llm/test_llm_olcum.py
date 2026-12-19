"""deneme/olc.py: bozma seti ölçümünün sayımı (issue #10). İnternete çıkmaz."""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import pytest

from app.llm import LlmIstegi, LlmZamanAsimi, SahteSaglayici

DENEME = Path(__file__).resolve().parents[3] / "deneme"


@pytest.fixture(scope="module")
def olc():
    sys.path.insert(0, str(DENEME))
    spec = importlib.util.spec_from_file_location("olc_betigi", DENEME / "olc.py")
    modul = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = modul
    spec.loader.exec_module(modul)
    yield modul
    sys.path.remove(str(DENEME))


ASIL = "Ali'nin 48 cevizi vardı. 15 cevizini kardeşine verdi. Kaç cevizi kaldı?"
SORULAR = [{"id": "s1", "metin": ASIL, "siklar": None, "islem": "48 - 15"}]
DOGRU = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]


def _bozma(bozuk_cumleleri, bozuk_islemi="48 + 15", tur="yon"):
    return [
        {
            "soru_id": "s1",
            "max_kelime": 10,
            "dogru": {"cumleler": DOGRU, "islem": "48 - 15", "siklar": None},
            "bozuk": {"cumleler": bozuk_cumleleri, "islem": bozuk_islemi, "siklar": None, "tur": tur},
        }
    ]


def _model(islemler: dict):
    """Metne göre işlem döndürür; değer `None` ise çözülemez, hata nesnesi ise fırlatılır."""

    def yanitla(istek: LlmIstegi):
        assert istek.amac == "islem_cikarma"  # ölçüm uyarlama yaptırmaz
        deger = islemler[json.loads(istek.kullanici)["metin"]]
        if isinstance(deger, Exception):
            return deger
        return json.dumps(
            {"islem": deger or "", "soru_hedefi": "x", "cozulebilir": deger is not None}
        )

    return SahteSaglayici(yanitla=yanitla)


BOZUK = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşinden aldı.", "Kaç cevizi oldu?"]


def _olc(olc, bozuk_cumleleri, bozuk_modeli, dogru_modeli="48 - 15", asil_modeli="48 - 15", **bozma):
    saglayici = _model(
        {ASIL: asil_modeli, " ".join(DOGRU): dogru_modeli, " ".join(bozuk_cumleleri): bozuk_modeli}
    )
    dogru, bozuk = olc.olc(saglayici, SORULAR, _bozma(bozuk_cumleleri, **bozma))
    return dogru, bozuk


def test_islem_degisince_fark_sayilir_ve_dogru_uyarlama_gecer(olc):
    dogru, bozuk = _olc(olc, BOZUK, "48 + 15")

    assert dogru.sonuc == "gecti"
    assert (bozuk.sonuc, bozuk.yakalayan) == ("fark", ["islem", "cevap"])
    assert bozuk.tur == "yon"


def test_model_bozuk_metinden_ayni_islemi_cikarirsa_kacmis_sayilir(olc):
    _, bozuk = _olc(olc, BOZUK, "48 - 15")

    assert (bozuk.sonuc, bozuk.islem_dogru) == ("gecti", False)


@pytest.mark.parametrize("bozuk_modeli", [None, LlmZamanAsimi("zaman aşımı"), "48 +"])
def test_islem_cikmadigi_icin_duran_yakalama_sayilmaz(olc, bozuk_modeli):
    _, bozuk = _olc(olc, BOZUK, bozuk_modeli)

    assert bozuk.sonuc == "denetlenemedi"
    assert (bozuk.hata is not None) == isinstance(bozuk_modeli, Exception)


def test_kodun_gordugu_fark_islem_cikmasa_da_yakalama_sayilir(olc):
    sayisi_bozuk = ["Ali'nin 84 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]

    _, bozuk = _olc(olc, sayisi_bozuk, None, tur="sayi")

    assert (bozuk.sonuc, bozuk.yakalayan) == ("fark", ["sayilar"])


def test_cozulemez_olmasi_beklenen_metinde_islem_yazmamak_dogrudur(olc):
    cozulemez = ["Ali'nin 48 cevizi var.", "Kardeşine ceviz verdi.", "Kaç cevizi kaldı?"]

    _, bozuk = _olc(olc, cozulemez, None, bozuk_islemi=None, tur="sayi")

    assert (bozuk.sonuc, bozuk.islem_dogru) == ("fark", True)


def test_ozet_orani_turu_ve_islem_dogrulugunu_sayar(olc):
    dogru, bozuk = _olc(olc, BOZUK, "48 + 15", dogru_modeli=None)

    ozet = olc.ozetle([dogru, bozuk])

    assert ozet["bozuk"] == {"adet": 1, "fark": 1, "denetlenemedi": 0, "gecti": 0}
    assert ozet["dogru"] == {"adet": 1, "fark": 0, "denetlenemedi": 1, "gecti": 0}
    assert ozet["turler"]["yon"] == {"adet": 1, "fark": 1, "denetlenemedi": 0, "gecti": 0}
    assert ozet["asil_islem_dogru"] == 1


def test_rapor_sayilari_modeli_ve_yanlis_sonuclari_yazar(olc):
    dogru, bozuk = _olc(olc, BOZUK, "48 - 15")

    rapor = olc.rapor([dogru, bozuk], saglayici="ornek", model="ornek-model", tarih="2026-12-19")

    assert "2026-12-19" in rapor and "ornek-model" in rapor
    assert "Kaçan bozuk soru | 1/1 (%100)" in rapor
    assert "Boşuna durdurulan doğru soru | 0/1 (%0)" in rapor
    assert "s1 bozuk (yon): geçti" in rapor


def test_sahte_olcum_dosyaya_yazilmaz(olc, tmp_path, monkeypatch, capsys):
    hedef = tmp_path / "olcum.md"
    monkeypatch.setattr(olc, "OLCUM_DOSYASI", hedef)

    assert olc.main(["--sahte", "--yaz"]) == 2
    assert not hedef.exists()


def test_sahte_akis_butun_seti_calistirir(olc, capsys):
    assert olc.main(["--sahte"]) == 0

    cikti = capsys.readouterr().out
    assert "20 soru" in cikti and "SAHTE" in cikti
    assert "Yakalanan bozuk soru (kodun gördüğü fark) | 20/20" in cikti


def test_yaz_secenegi_onceki_olcumu_silmeden_ekler(olc, tmp_path, monkeypatch):
    hedef = tmp_path / "olcum.md"
    hedef.write_text("# Ölçüm\n\n## eski ölçüm\n", encoding="utf-8")
    monkeypatch.setattr(olc, "OLCUM_DOSYASI", hedef)
    monkeypatch.setattr(olc, "canli_saglayici", lambda: olc.sahte_saglayici())

    assert olc.main(["--yaz", "--not", "prompt değişmeden önce"]) == 0

    metin = hedef.read_text(encoding="utf-8")
    assert metin.startswith("# Ölçüm\n\n## eski ölçüm\n")
    assert "prompt değişmeden önce" in metin and "Yakalanan bozuk soru" in metin


@pytest.mark.parametrize(("ayar", "beklenen"), [(None, 1), ("0", 0)])
def test_sayfa_suresi_uygulamadaki_gibi_uyari_notu_cagrisini_da_icerir(olc, monkeypatch, ayar, beklenen):
    """Uyarı notu varsayılan açıktır; süreye katılmazsa sayfa süresi olduğundan kısa çıkar."""
    if ayar is None:
        monkeypatch.delenv("UYARI_NOTU", raising=False)
    else:
        monkeypatch.setenv("UYARI_NOTU", ayar)

    def yanitla(istek: LlmIstegi):
        if istek.amac == "uyarlama":
            return json.dumps({"cumleler": DOGRU}, ensure_ascii=False)
        if istek.amac == "uyari":
            return '{"uyari_notu": null}'
        return json.dumps({"islem": "48 - 15", "soru_hedefi": "x", "cozulebilir": True})

    saglayici = SahteSaglayici(yanitla=yanitla)

    sayfa = olc.sayfa_suresi(saglayici, SORULAR, 4)

    assert sayfa["gecen"] == 1
    assert [i.amac for i in saglayici.istekler].count("uyari") == beklenen


def test_sayfa_suresi_uygulamanin_es_zamanli_ayariyla_olculur(olc, monkeypatch, capsys):
    """Hız sınırı yüzünden ayar düşürülmüşse ölçüm de o ayarla yapılır."""
    monkeypatch.setenv("UYARLAMA_ES_ZAMANLI", "2")
    monkeypatch.setattr(olc, "canli_saglayici", lambda: olc.sahte_saglayici())

    assert olc.main([]) == 0

    assert "2 eş zamanlı çağrı" in capsys.readouterr().out


def test_hiz_siniri_beklemesi_denetim_suresine_katilmaz_ve_ayrica_yazilir(olc):
    class Bekleyen:
        """Her çağrıdan önce hız sınırı beklemesi yapan sağlayıcı."""

        ad = model = "sahte"

        def __init__(self, ic):
            self.ic, self.beklenen_sure = ic, 0.0

        def tamamla(self, istek):
            baslangic = time.perf_counter()
            time.sleep(0.2)
            self.beklenen_sure += time.perf_counter() - baslangic
            return self.ic.tamamla(istek)

    saglayici = Bekleyen(_model({ASIL: "48 - 15", " ".join(DOGRU): "48 - 15", " ".join(BOZUK): "48 + 15"}))

    sonuclar = olc.olc(saglayici, SORULAR, _bozma(BOZUK))

    assert all(0 <= s.sure < 0.15 for s in sonuclar)
    rapor = olc.rapor(sonuclar, saglayici="s", model="m", tarih="2026-12-19", bekleme=42.4)
    assert "Hız sınırı beklemesi (denetim sürelerine katılmadı): 42 sn" in rapor
