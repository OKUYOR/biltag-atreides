"""Uyarlama hattı ve uçları (issue #7, docs/11-ornek-json.md bölüm 4, 5, 11, 13).

Sahte sağlayıcıyla, internetsiz çalışır. Öğrenci ve kâğıt kaydı, henüz uçları olmadığı
veya OCR gerektirdiği için doğrudan veritabanına yazılır.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.llm import LlmIstegi, LlmZamanAsimi, SahteSaglayici
from app.modeller import Kagit, Ogrenci, OgrenciAyarlari, Soru
from app.uyarlama import hat

API = "/api/v1"
ASIL = "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"
DOGRU = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]
ALDI = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşinden aldı.", "Kaç cevizi oldu?"]
ALDI_GEREKCE = "İşlem değişti: asıl soruda 48 - 15 = 33, yeni hâlinde 48 + 15 = 63."
ASIL2 = "Bir sınıfta 12 kız ve 9 erkek öğrenci vardır. Sınıfta toplam kaç öğrenci vardır?"
DOGRU2 = ["Bir sınıfta 12 kız öğrenci var.", "9 erkek öğrenci var.", "Sınıfta toplam kaç öğrenci var?"]
ATLANAN = "Aşağıdaki şekilde kaç üçgen vardır?"
GRAFIKLI = "Aşağıdaki grafiğe göre en çok satılan ay ile en az satılan ay arasındaki fark kaçtır?"
GRAFIKLI_DOGRU = ["Grafiğe bak.", "En çok ve en az satılan ayı bul.", "Aradaki fark kaç?"]
OGRENCI_ADI = "Deniz Örnekoğlu"


class SahteModel:
    """Soruya göre doğru uyarlamayı, metne göre işlemi döndürür. `bozuk` kümesindeki
    sorular için uyarlama hep zaman aşımına uğrar."""

    def __init__(self) -> None:
        self.uyarlamalar = {ASIL: DOGRU, ASIL2: DOGRU2, GRAFIKLI: GRAFIKLI_DOGRU}
        self.islemler = {
            ASIL: "48 - 15",
            " ".join(DOGRU): "48 - 15",
            " ".join(ALDI): "48 + 15",
            ASIL2: "12 + 9",
            " ".join(DOGRU2): "12 + 9",
        }
        self.bozuk: set[str] = set()
        self.cagri_sirasinda = None  # her çağrıda çalışan isteğe bağlı fonksiyon

    def __call__(self, istek: LlmIstegi) -> str | Exception:
        if self.cagri_sirasinda is not None:
            self.cagri_sirasinda(istek)
        govde = json.loads(istek.kullanici)
        if istek.amac == "uyarlama":
            if govde["soru_metni"] in self.bozuk:
                return LlmZamanAsimi("zaman aşımı")
            return json.dumps({"cumleler": self.uyarlamalar[govde["soru_metni"]]}, ensure_ascii=False)
        if istek.amac == "uyari":
            return '{"uyari_notu": null}'
        return json.dumps(
            {"islem": self.islemler[govde["metin"]], "soru_hedefi": "sayı", "cozulebilir": True},
            ensure_ascii=False,
        )


@pytest.fixture
def model():
    return SahteModel()


@pytest.fixture
def sahte(uygulama, model):
    saglayici = SahteSaglayici(yanitla=model, ad="sahte-saglayici", model="sahte-model")
    uygulama.state.llm_saglayici = saglayici
    return saglayici


def _kayit_ol(istemci: TestClient, eposta: str) -> str:
    yanit = istemci.post(
        f"{API}/hesap/kayit",
        json={"ad": "Örnek Öğretmen", "eposta": eposta, "parola": "Gizli-Parola-7391"},
    )
    assert yanit.status_code == 201, yanit.text
    return yanit.json()["id"]


@pytest.fixture
def ogretmen(istemci) -> str:
    return _kayit_ol(istemci, "ogretmen@ornek.test")


@pytest.fixture
def baska_istemci(uygulama):
    with TestClient(uygulama) as baska:
        _kayit_ol(baska, "baska@ornek.test")
        yield baska


def _db(uygulama):
    return uygulama.state.oturum_fabrikasi()


def _kagit(uygulama, ogretmen_id: str, sorular, durum: str = "metin_onaylandi") -> tuple[str, list[str]]:
    with _db(uygulama) as db:
        kagit = Kagit(ogretmen_id=ogretmen_id, baslik="Problemler", sinif=3, kaynak="fotograf", durum=durum)
        db.add(kagit)
        db.flush()
        kimlikler = []
        for sira, (metin, siklar, atla) in enumerate(sorular, start=1):
            soru = Soru(kagit_id=kagit.id, sira=sira, etiket=f"{sira}.", asil_metin=metin, siklar=siklar, atla=atla)
            db.add(soru)
            db.flush()
            kimlikler.append(soru.id)
        db.commit()
        return kagit.id, kimlikler


def _ogrenci(uygulama, ogretmen_id: str, ad: str = OGRENCI_ADI, max_kelime: int = 10) -> str:
    with _db(uygulama) as db:
        ogrenci = Ogrenci(ogretmen_id=ogretmen_id, ad=ad, sinif=3)
        db.add(ogrenci)
        db.flush()
        db.add(OgrenciAyarlari(ogrenci_id=ogrenci.id, max_kelime=max_kelime))
        db.commit()
        return ogrenci.id


def _uyarla(istemci, kagit_id: str, ogrenci_idleri: list[str]):
    return istemci.post(f"{API}/kagitlar/{kagit_id}/uyarla", json={"ogrenci_idleri": ogrenci_idleri})


def _sonuc(istemci, kagit_id: str) -> dict:
    yanit = istemci.get(f"{API}/kagitlar/{kagit_id}")
    assert yanit.status_code == 200, yanit.text
    return yanit.json()


def _uk(sonuc: dict, ogrenci_id: str) -> dict:
    (uk,) = [u for u in sonuc["uyarlanmis_kagitlar"] if u["ogrenci_id"] == ogrenci_id]
    return uk


def _hata_kodu(yanit) -> str:
    return yanit.json()["hata"]["kod"]


# --- Başlatma ve sonuç -------------------------------------------------------


def test_iki_ogrenci_icin_iki_ayri_kagit_uretilir(istemci, uygulama, ogretmen, sahte):
    kagit_id, (soru_id,) = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    ogr_a = _ogrenci(uygulama, ogretmen, "Öğrenci A", max_kelime=10)
    ogr_b = _ogrenci(uygulama, ogretmen, "Öğrenci B", max_kelime=6)

    yanit = _uyarla(istemci, kagit_id, [ogr_a, ogr_b])

    assert yanit.status_code == 202
    assert yanit.json() == {"kagit_id": kagit_id, "durum": "uyarlaniyor"}
    sonuc = _sonuc(istemci, kagit_id)
    assert sonuc["surum"] == "1.0"
    assert sonuc["kagit"]["durum"] == "hazir"
    assert sonuc["ilerleme"] is None
    assert sonuc["uretim"] == {"saglayici": "sahte-saglayici", "model": "sahte-model"}
    assert sonuc["sorular"][0]["asil_islem"] == "48 - 15"
    assert sonuc["sorular"][0]["asil_cevap"] == "33"

    uk_a, uk_b = _uk(sonuc, ogr_a), _uk(sonuc, ogr_b)
    assert uk_a["id"] != uk_b["id"]
    assert {uk_a["isaret_no"], uk_b["isaret_no"]} == {1, 2}
    assert (uk_a["ayarlar"]["max_kelime"], uk_b["ayarlar"]["max_kelime"]) == (10, 6)
    for uk in (uk_a, uk_b):
        assert uk["isaret"] == "□"
        assert uk["durum"] == "onaya_hazir"
        (soru,) = uk["sorular"]
        assert soru["soru_id"] == soru_id
        assert soru["cumleler"] == DOGRU
        assert (soru["durum"], soru["cevap"], soru["deneme"]) == ("gecti", "33", 1)
    assert uk_a["sorular"][0]["id"] != uk_b["sorular"][0]["id"]


def test_asil_islem_soru_basina_bir_kez_uyarlama_ogrenci_basina_ayri_yapilir(
    istemci, uygulama, ogretmen, sahte
):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    ogrenciler = [_ogrenci(uygulama, ogretmen, f"Öğrenci {i}") for i in range(3)]

    _uyarla(istemci, kagit_id, ogrenciler)

    asil_islem_istekleri = [
        i for i in sahte.istekler if i.amac == "islem_cikarma" and json.loads(i.kullanici)["metin"] == ASIL
    ]
    assert len(asil_islem_istekleri) == 1
    assert len([i for i in sahte.istekler if i.amac == "uyarlama"]) == 3


def test_atlanan_soru_islenmez_gonderilmez_ve_ogrenci_listesine_girmez(istemci, uygulama, ogretmen, sahte):
    kagit_id, (_, atlanan_id) = _kagit(uygulama, ogretmen, [(ASIL, None, False), (ATLANAN, None, True)])
    ogr = _ogrenci(uygulama, ogretmen)

    _uyarla(istemci, kagit_id, [ogr])

    assert all(ATLANAN not in i.kullanici for i in sahte.istekler)
    sonuc = _sonuc(istemci, kagit_id)
    atlanan = next(s for s in sonuc["sorular"] if s["id"] == atlanan_id)
    assert (atlanan["atla"], atlanan["asil_islem"], atlanan["asil_cevap"]) == (True, None, None)
    assert atlanan_id not in [s["soru_id"] for s in _uk(sonuc, ogr)["sorular"]]
    assert len(_uk(sonuc, ogr)["sorular"]) == 1


def test_ilerleme_is_surerken_dolu_bitince_bos(istemci, uygulama, ogretmen, sahte, model):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False), (ASIL2, None, False)])
    ogr = _ogrenci(uygulama, ogretmen)
    gorulen = []
    model.cagri_sirasinda = lambda istek: gorulen.append(hat.ilerleme_al(kagit_id))

    _uyarla(istemci, kagit_id, [ogr])

    assert gorulen and all(i is not None and i["toplam"] == 2 for i in gorulen)
    assert all(i["tamamlanan"] < i["toplam"] for i in gorulen)
    assert hat.ilerleme_al(kagit_id) is None
    assert _sonuc(istemci, kagit_id)["ilerleme"] is None


def test_metni_onaylanmamis_kagit_409(istemci, uygulama, ogretmen, sahte):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)], durum="metin_onayi")
    yanit = _uyarla(istemci, kagit_id, [_ogrenci(uygulama, ogretmen)])
    assert (yanit.status_code, _hata_kodu(yanit)) == (409, "METIN_ONAYSIZ")


def test_uyarlama_surerken_yeni_uyarlama_409(istemci, uygulama, ogretmen, sahte):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)], durum="uyarlaniyor")
    hat._ilerleme_baslat(kagit_id, 1)  # iş bu süreçte sürüyor
    try:
        yanit = _uyarla(istemci, kagit_id, [_ogrenci(uygulama, ogretmen)])
    finally:
        hat._ilerleme_bitir(kagit_id)
    assert (yanit.status_code, _hata_kodu(yanit)) == (409, "UYARLANIYOR")
    assert sahte.istekler == []


def test_llm_ayari_yoksa_502_ve_kagit_degismez(istemci, uygulama, ogretmen):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])

    yanit = _uyarla(istemci, kagit_id, [_ogrenci(uygulama, ogretmen)])

    assert (yanit.status_code, _hata_kodu(yanit)) == (502, "LLM_ULASILAMADI")
    assert _sonuc(istemci, kagit_id)["kagit"]["durum"] == "metin_onaylandi"


def test_model_hic_yanit_vermezse_soru_asil_metinle_durur(istemci, uygulama, ogretmen, sahte, model):
    model.bozuk.add(ASIL)
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    ogr = _ogrenci(uygulama, ogretmen)

    _uyarla(istemci, kagit_id, [ogr])

    uk = _uk(_sonuc(istemci, kagit_id), ogr)
    (soru,) = uk["sorular"]
    assert soru["durum"] == "durduruldu"
    assert soru["cumleler"] == [ASIL]
    assert soru["gerekce"].startswith("Üretilemedi")
    assert soru["deneme"] == 3
    assert soru["asli_kullanildi"] is False
    assert soru["denetim"]["islem"]["gecti"] is False
    assert uk["durum"] == "durduruldu"


# --- Yetki -------------------------------------------------------------------


def test_baska_ogretmenin_kayitlari_404(istemci, baska_istemci, uygulama, ogretmen, sahte):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    ogr = _ogrenci(uygulama, ogretmen)
    _uyarla(istemci, kagit_id, [ogr])
    uk = _uk(_sonuc(istemci, kagit_id), ogr)
    us_id = uk["sorular"][0]["id"]

    yanitlar = [
        baska_istemci.get(f"{API}/kagitlar/{kagit_id}"),
        _uyarla(baska_istemci, kagit_id, [ogr]),
        baska_istemci.patch(f"{API}/uyarlanmis-sorular/{us_id}", json={"cumleler": DOGRU}),
        baska_istemci.post(f"{API}/uyarlanmis-sorular/{us_id}/yeniden-uret"),
        baska_istemci.post(f"{API}/uyarlanmis-sorular/{us_id}/asli-kullan"),
        baska_istemci.post(f"{API}/uyarlanmis-kagitlar/{uk['id']}/onay"),
        baska_istemci.get(f"{API}/uyarlanmis-kagitlar/{uk['id']}/baski"),
    ]
    assert [y.status_code for y in yanitlar] == [404] * len(yanitlar)
    assert {_hata_kodu(y) for y in yanitlar} == {"BULUNAMADI"}


def test_baska_ogretmenin_ogrencisiyle_uyarlama_404(istemci, baska_istemci, uygulama, ogretmen, sahte):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    baska_id = baska_istemci.get(f"{API}/hesap/ben").json()["id"]
    yabanci_ogrenci = _ogrenci(uygulama, baska_id)

    yanit = _uyarla(istemci, kagit_id, [yabanci_ogrenci])

    assert (yanit.status_code, _hata_kodu(yanit)) == (404, "BULUNAMADI")
    assert sahte.istekler == []


def test_giris_yoksa_401(istemci, uygulama):
    assert istemci.get(f"{API}/kagitlar/yok").status_code == 401
    assert istemci.get(f"{API}/giden-veri").status_code == 401


# --- Düzeltme, yeniden üretim, asıl soru ------------------------------------


def _hazir(istemci, uygulama, ogretmen, sorular=None) -> tuple[str, str, dict]:
    kagit_id, _ = _kagit(uygulama, ogretmen, sorular or [(ASIL, None, False)])
    ogr = _ogrenci(uygulama, ogretmen)
    assert _uyarla(istemci, kagit_id, [ogr]).status_code == 202
    return kagit_id, ogr, _uk(_sonuc(istemci, kagit_id), ogr)


def test_aldi_duzeltmesi_yeniden_denetlenir_ve_durdurulur(istemci, uygulama, ogretmen, sahte):
    kagit_id, ogr, uk = _hazir(istemci, uygulama, ogretmen)
    us_id = uk["sorular"][0]["id"]

    yanit = istemci.patch(f"{API}/uyarlanmis-sorular/{us_id}", json={"cumleler": ALDI})

    assert yanit.status_code == 200, yanit.text
    soru = yanit.json()
    assert soru["durum"] == "durduruldu"
    assert soru["gerekce"] == ALDI_GEREKCE
    assert (soru["cumleler"], soru["islem"], soru["cevap"]) == (ALDI, "48 + 15", "63")
    assert soru["elle_duzeltildi"] is True
    assert _uk(_sonuc(istemci, kagit_id), ogr)["durum"] == "durduruldu"

    onay = istemci.post(f"{API}/uyarlanmis-kagitlar/{uk['id']}/onay")
    assert (onay.status_code, _hata_kodu(onay)) == (409, "DURDURULMUS_SORU_VAR")


def test_dogru_elle_duzeltme_gecer(istemci, uygulama, ogretmen, sahte, model):
    _, _, uk = _hazir(istemci, uygulama, ogretmen)
    duzeltilmis = ["Ali'nin 48 cevizi var.", "Kardeşine 15 ceviz verdi.", "Kaç cevizi kaldı?"]
    model.islemler[" ".join(duzeltilmis)] = "48 - 15"

    soru = istemci.patch(f"{API}/uyarlanmis-sorular/{uk['sorular'][0]['id']}", json={"cumleler": duzeltilmis}).json()

    assert (soru["durum"], soru["cumleler"], soru["elle_duzeltildi"]) == ("gecti", duzeltilmis, True)


def test_yeniden_uretim_durdurulan_soruyu_duzeltir(istemci, uygulama, ogretmen, sahte):
    kagit_id, ogr, uk = _hazir(istemci, uygulama, ogretmen)
    us_id = uk["sorular"][0]["id"]
    istemci.patch(f"{API}/uyarlanmis-sorular/{us_id}", json={"cumleler": ALDI})

    yanit = istemci.post(f"{API}/uyarlanmis-sorular/{us_id}/yeniden-uret")

    assert yanit.status_code == 200, yanit.text
    soru = yanit.json()
    assert (soru["durum"], soru["cumleler"], soru["elle_duzeltildi"]) == ("gecti", DOGRU, False)
    assert _uk(_sonuc(istemci, kagit_id), ogr)["durum"] == "onaya_hazir"


def test_asil_soru_kullanilinca_tek_cumle_asil_metindir(istemci, uygulama, ogretmen, sahte):
    kagit_id, ogr, uk = _hazir(istemci, uygulama, ogretmen)
    us_id = uk["sorular"][0]["id"]
    istemci.patch(f"{API}/uyarlanmis-sorular/{us_id}", json={"cumleler": ALDI})

    soru = istemci.post(f"{API}/uyarlanmis-sorular/{us_id}/asli-kullan").json()

    assert (soru["cumleler"], soru["asli_kullanildi"], soru["durum"]) == ([ASIL], True, "gecti")
    assert (soru["islem"], soru["cevap"]) == ("48 - 15", "33")
    assert soru["elle_duzeltildi"] is False
    assert _uk(_sonuc(istemci, kagit_id), ogr)["durum"] == "onaya_hazir"


# --- Onay ve baskı ----------------------------------------------------------


def test_onaysiz_baski_409_onaydan_sonra_baski_gelir(istemci, uygulama, ogretmen, sahte):
    kagit_id, ogr, uk = _hazir(istemci, uygulama, ogretmen, [(ASIL, None, False), (ATLANAN, None, True)])

    onaysiz = istemci.get(f"{API}/uyarlanmis-kagitlar/{uk['id']}/baski")
    assert (onaysiz.status_code, _hata_kodu(onaysiz)) == (409, "KAGIT_ONAYSIZ")

    onay = istemci.post(f"{API}/uyarlanmis-kagitlar/{uk['id']}/onay")
    assert onay.status_code == 200, onay.text
    assert (onay.json()["id"], onay.json()["durum"]) == (uk["id"], "onaylandi")
    assert onay.json()["onay_zamani"]

    baski = istemci.get(f"{API}/uyarlanmis-kagitlar/{uk['id']}/baski")
    assert baski.status_code == 200, baski.text
    govde = baski.json()
    assert govde["kagit"] == {"id": kagit_id, "baslik": "Problemler", "sinif": 3}
    assert (govde["isaret"], govde["isaret_no"]) == ("□", uk["isaret_no"])
    assert [(s["sira"], s["etiket"], s["degisti"], s["cumleler"]) for s in govde["sorular"]] == [
        (1, "1.", True, DOGRU),
        (2, "2.", False, None),
    ]
    assert OGRENCI_ADI not in baski.text


def test_asil_soru_kullanilan_soru_baskida_degismez(istemci, uygulama, ogretmen, sahte):
    _, _, uk = _hazir(istemci, uygulama, ogretmen)
    istemci.post(f"{API}/uyarlanmis-sorular/{uk['sorular'][0]['id']}/asli-kullan")
    istemci.post(f"{API}/uyarlanmis-kagitlar/{uk['id']}/onay")

    (soru,) = istemci.get(f"{API}/uyarlanmis-kagitlar/{uk['id']}/baski").json()["sorular"]

    assert (soru["degisti"], soru["cumleler"]) == (False, None)


def test_onaylanmis_kagitta_duzeltme_onayi_dusurur(istemci, uygulama, ogretmen, sahte):
    kagit_id, ogr, uk = _hazir(istemci, uygulama, ogretmen)
    istemci.post(f"{API}/uyarlanmis-kagitlar/{uk['id']}/onay")

    istemci.post(f"{API}/uyarlanmis-sorular/{uk['sorular'][0]['id']}/yeniden-uret")

    assert _uk(_sonuc(istemci, kagit_id), ogr)["durum"] == "onaya_hazir"
    assert istemci.get(f"{API}/uyarlanmis-kagitlar/{uk['id']}/baski").status_code == 409


def test_ikinci_uyarlama_onayi_sifirlar_isaret_no_kalir_diger_ogrenci_etkilenmez(
    istemci, uygulama, ogretmen, sahte
):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    ogr_a, ogr_b = _ogrenci(uygulama, ogretmen, "Öğrenci A"), _ogrenci(uygulama, ogretmen, "Öğrenci B")
    _uyarla(istemci, kagit_id, [ogr_a, ogr_b])
    ilk = _sonuc(istemci, kagit_id)
    for ogr in (ogr_a, ogr_b):
        assert istemci.post(f"{API}/uyarlanmis-kagitlar/{_uk(ilk, ogr)['id']}/onay").status_code == 200

    assert _uyarla(istemci, kagit_id, [ogr_a]).status_code == 202

    ikinci = _sonuc(istemci, kagit_id)
    yeni_a, eski_a = _uk(ikinci, ogr_a), _uk(ilk, ogr_a)
    assert yeni_a["durum"] == "onaya_hazir"
    assert yeni_a["id"] != eski_a["id"]
    assert yeni_a["isaret_no"] == eski_a["isaret_no"]
    assert _uk(ikinci, ogr_b) == {**_uk(ilk, ogr_b), "durum": "onaylandi"}
    assert istemci.get(f"{API}/uyarlanmis-kagitlar/{eski_a['id']}/baski").status_code == 404


# --- Dışarı giden veri ------------------------------------------------------


def test_her_llm_cagrisi_giden_veriye_yazilir_ogrenci_bilgisi_gitmez(istemci, uygulama, ogretmen, sahte):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    ogr = _ogrenci(uygulama, ogretmen, OGRENCI_ADI)
    _uyarla(istemci, kagit_id, [ogr])

    for istek in sahte.istekler:
        giden = "\n".join(filter(None, (istek.sistem, istek.kullanici, istek.duzeltme)))
        assert OGRENCI_ADI not in giden
        assert "Örnekoğlu" not in giden
        assert '"sinif"' not in giden
        assert ogr not in giden

    yanit = istemci.get(f"{API}/giden-veri")
    assert yanit.status_code == 200, yanit.text
    govde = yanit.json()
    assert len(govde["kayitlar"]) == len(sahte.istekler) == 4  # uyarı notu ayrı bir çağrıdır
    assert {k["amac"] for k in govde["kayitlar"]} == {"uyarlama", "islem_cikarma", "uyari"}
    assert all(k["model"] == "sahte-model" for k in govde["kayitlar"])
    assert govde["toplam_bayt"] == sum(k["giden_bayt"] for k in govde["kayitlar"])
    assert any(ASIL in k["giden_metin"] for k in govde["kayitlar"])
    assert OGRENCI_ADI not in yanit.text


def test_giden_veri_yalnizca_ogretmenin_kendi_kayitlarini_dondurur(
    istemci, baska_istemci, uygulama, ogretmen, sahte
):
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    _uyarla(istemci, kagit_id, [_ogrenci(uygulama, ogretmen)])

    assert baska_istemci.get(f"{API}/giden-veri").json() == {"toplam_bayt": 0, "kayitlar": []}


# --- Eşzamanlılık ayarı ------------------------------------------------------


@pytest.mark.parametrize(("deger", "beklenen"), [(None, 4), ("8", 8), ("1", 1), ("0", 4), ("abc", 4)])
def test_es_zamanli_cagri_sayisi_ortamdan_ayarlanir(monkeypatch, deger, beklenen):
    if deger is None:
        monkeypatch.delenv("UYARLAMA_ES_ZAMANLI", raising=False)
    else:
        monkeypatch.setenv("UYARLAMA_ES_ZAMANLI", deger)
    assert hat.es_zamanli_sayisi() == beklenen


# --- cevabı görsele bağlı soru (#58) -------------------------------------------


def test_gorsele_bagli_soru_islem_cagrisi_olmadan_gecer(istemci, uygulama, ogretmen, sahte):
    kagit_id, ogr, uk = _hazir(istemci, uygulama, ogretmen, [(GRAFIKLI, None, False)])

    soru = uk["sorular"][0]
    assert soru["durum"] == "gecti", soru["gerekce"]
    assert soru["gerekce"] == "Cevap görsele bağlı, hesaplanmadı; metin denetlendi."
    assert soru["denetim"]["islem"]["hesaplanmadi"] is True
    assert soru["denetim"]["gonderme"]["gecti"] is True
    assert [i for i in sahte.istekler if i.amac == "islem_cikarma"] == []
    assert _uk(_sonuc(istemci, kagit_id), ogr)["durum"] == "onaya_hazir"


def test_gorsele_bagli_soruda_grafik_silinen_duzeltme_durur_asli_kullan_gecer(
    istemci, uygulama, ogretmen, sahte
):
    _, _, uk = _hazir(istemci, uygulama, ogretmen, [(GRAFIKLI, None, False)])
    us_id = uk["sorular"][0]["id"]

    soru = istemci.patch(
        f"{API}/uyarlanmis-sorular/{us_id}", json={"cumleler": ["En çok ve en az satılan ayın farkı kaç?"]}
    ).json()
    assert soru["durum"] == "durduruldu"
    assert soru["gerekce"] == 'Asıl metinde "grafik" geçiyor, yenisinde yok.'

    asli = istemci.post(f"{API}/uyarlanmis-sorular/{us_id}/asli-kullan").json()
    assert asli["durum"] == "gecti"
    assert asli["denetim"]["cevap"]["hesaplanmadi"] is True
    assert [i for i in sahte.istekler if i.amac == "islem_cikarma"] == []


# --- üst sorunun görseline bağlı alt soru (#81) ---------------------------------


UST_GRAFIK = "Aşağıdaki sütun grafiğinde bir kantinde aylara göre satılan simit sayıları verilmiştir."
ALT = "En çok simit satılan ay ile en az simit satılan ay arasındaki farkı bulunuz."
ALT_DOGRU = ["En çok simit satılan ayı bul.", "En az simit satılan ayı bul.", "Aradaki farkı bul."]


def _alt_soruyu_uyarla(istemci, uygulama, ogretmen, model, ust, alt, *, ust_atla=False) -> dict:
    model.uyarlamalar.update({ust: [ust], alt: ALT_DOGRU if alt == ALT else [alt]})
    model.islemler.update({ust: "1", alt: "1", " ".join(ALT_DOGRU): "1"})
    kagit_id, (_, alt_id) = _kagit(uygulama, ogretmen, [(ust, None, ust_atla), (alt, None, False)])
    with _db(uygulama) as db:
        db.get(Soru, alt_id).etiket = "1-b)"
        db.commit()
    ogr = _ogrenci(uygulama, ogretmen)
    assert _uyarla(istemci, kagit_id, [ogr]).status_code == 202
    return next(s for s in _uk(_sonuc(istemci, kagit_id), ogr)["sorular"] if s["soru_id"] == alt_id)


@pytest.mark.parametrize("ust_atla", [False, True])
def test_ustu_grafikli_alt_soru_islem_cagrisi_olmadan_gecer(
    istemci, uygulama, ogretmen, sahte, model, ust_atla
):
    soru = _alt_soruyu_uyarla(istemci, uygulama, ogretmen, model, UST_GRAFIK, ALT, ust_atla=ust_atla)

    assert soru["durum"] == "gecti", soru["gerekce"]
    assert soru["denetim"]["cevap"]["hesaplanmadi"] is True
    assert [i for i in sahte.istekler if i.amac == "islem_cikarma"] == []


@pytest.mark.parametrize("ust, alt", [
    ("Aşağıdaki soruları cevaplayınız.", ALT),  # yalnız yön sözü: görsel yok
    ("Bir işçi günde kaç saat çalıştığını yazıyor.", ALT),  # "saat" tek başına görsel değil
    (UST_GRAFIK, "Bir ayda 45 simit satan kantin 3 ayda kaç simit satar?"),  # alt soruda rakam var
])
def test_gorsele_bagli_sayilmayan_alt_sorunun_islemi_denetlenir(
    istemci, uygulama, ogretmen, sahte, model, ust, alt
):
    soru = _alt_soruyu_uyarla(istemci, uygulama, ogretmen, model, ust, alt)

    assert "hesaplanmadi" not in soru["denetim"]["cevap"]
    assert [i for i in sahte.istekler if i.amac == "islem_cikarma"] != []
