"""İşaretlerden ayar önerisi uçları (docs/11-ornek-json.md bölüm 6 ve 12)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.modeller import (
    CozumIsareti,
    Kagit,
    Ogrenci,
    OgrenciAyarlari,
    Soru,
    UyarlanmisKagit,
    UyarlanmisSoru,
)

API = "/api/v1"
UZUN = "Ali bugün pazardan annesi için tam on iki elma aldı."  # 10 kelime
KISA = "Kaç elma var?"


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


def _kur(uygulama, ogretmen_id: str, metinler: list[str], max_kelime: int = 10, asli=()):
    """Bir öğrencinin uyarlanmış kâğıdı: (uk_id, ogrenci_id, soru_id listesi).
    `asli` içindeki sıralarda öğretmen asıl soruyu kullanmıştır."""
    with uygulama.state.oturum_fabrikasi() as db:
        kagit = Kagit(ogretmen_id=ogretmen_id, baslik="P", sinif=3, kaynak="fotograf", durum="hazir")
        ogrenci = Ogrenci(ogretmen_id=ogretmen_id, ad="Öğrenci A", sinif=3)
        db.add_all([kagit, ogrenci])
        db.flush()
        db.add(OgrenciAyarlari(ogrenci_id=ogrenci.id, max_kelime=max_kelime))
        uk = UyarlanmisKagit(
            kagit_id=kagit.id, ogrenci_id=ogrenci.id, isaret_no=1, ayarlar={"max_kelime": max_kelime}
        )
        db.add(uk)
        soru_idleri = []
        for sira, metin in enumerate(metinler, start=1):
            soru = Soru(kagit_id=kagit.id, sira=sira, etiket=f"{sira}.", asil_metin=metin)
            db.add(soru)
            db.flush()
            uk.sorular.append(
                UyarlanmisSoru(soru_id=soru.id, metin=metin, durum="gecti", asli_kullanildi=sira in asli)
            )
            soru_idleri.append(soru.id)
        db.commit()
        return uk.id, ogrenci.id, soru_idleri


def _oneri(istemci, uk_id: str, soru_idleri: list[str], sonuclar: list[str]):
    isaretler = [{"soru_id": s, "sonuc": r} for s, r in zip(soru_idleri, sonuclar)]
    return istemci.post(f"{API}/uyarlanmis-kagitlar/{uk_id}/cozum/oneri", json={"isaretler": isaretler})


def _karar(istemci, uk_id: str, kabul: bool):
    return istemci.post(f"{API}/uyarlanmis-kagitlar/{uk_id}/cozum/oneri/karar", json={"kabul": kabul})


def _isaret_sayisi(uygulama) -> int:
    with uygulama.state.oturum_fabrikasi() as db:
        return db.scalar(select(func.count()).select_from(CozumIsareti))


def _max_kelime(uygulama, ogrenci_id: str) -> int:
    with uygulama.state.oturum_fabrikasi() as db:
        return db.get(OgrenciAyarlari, ogrenci_id).max_kelime


def test_isaretler_yazilir_ve_oneri_belgedeki_bicimde_doner(istemci, uygulama, ogretmen):
    uk_id, ogrenci_id, sorular = _kur(uygulama, ogretmen, [KISA, f"{UZUN} {KISA}", UZUN])

    yanit = _oneri(istemci, uk_id, list(reversed(sorular)), ["bos", "bos", "dogru"])

    assert yanit.status_code == 200, yanit.text
    assert yanit.json() == {
        "uyarlanmis_kagit_id": uk_id,
        "isaretler": [
            {"soru_id": sorular[0], "sonuc": "dogru", "en_uzun_cumle": 3},
            {"soru_id": sorular[1], "sonuc": "bos", "en_uzun_cumle": 10},
            {"soru_id": sorular[2], "sonuc": "bos", "en_uzun_cumle": 10},
        ],
        "oneri": {
            "ayar": "max_kelime",
            "simdiki": 10,
            "onerilen": 8,
            "gerekce": "Boş kalan 2 sorunun ikisinde de 10 veya daha çok kelimelik cümle var.",
        },
        "mesaj": None,
        "durum": "ogretmen_onayi_bekliyor",
    }
    assert _isaret_sayisi(uygulama) == 3
    assert _max_kelime(uygulama, ogrenci_id) == 10  # öğretmen kabul etmeden uygulanmaz


def test_asil_soru_kullanildiysa_cumle_uzunlugu_asil_metnin_cumlelerinden_olculur(
    istemci, uygulama, ogretmen
):
    iki_cumle = "Ali'nin 3 elması var. Kaç elması var?"
    uk_id, _, sorular = _kur(uygulama, ogretmen, [iki_cumle, KISA, KISA], asli={1})

    yanit = _oneri(istemci, uk_id, sorular, ["dogru", "dogru", "dogru"])

    assert yanit.json()["isaretler"][0]["en_uzun_cumle"] == 4


def test_yeniden_isaretleme_onceki_isaretlerin_yerine_gecer(istemci, uygulama, ogretmen):
    uk_id, _, sorular = _kur(uygulama, ogretmen, [KISA, KISA, KISA])

    _oneri(istemci, uk_id, sorular, ["bos", "bos", "bos"])
    yanit = _oneri(istemci, uk_id, sorular, ["dogru", "dogru", "dogru"])

    assert yanit.status_code == 200, yanit.text
    assert yanit.json()["oneri"] is None and yanit.json()["mesaj"]
    assert _isaret_sayisi(uygulama) == 3


@pytest.mark.parametrize("bozuk", ["eksik", "fazla", "yabanci"])
def test_her_soru_tam_bir_kez_isaretlenmeli(istemci, uygulama, ogretmen, bozuk):
    uk_id, _, sorular = _kur(uygulama, ogretmen, [KISA, KISA, KISA])
    idler = {"eksik": sorular[:2], "fazla": [*sorular, "yok"], "yabanci": [*sorular[:2], "yok"]}[bozuk]

    yanit = _oneri(istemci, uk_id, idler, ["dogru"] * len(idler))

    assert yanit.status_code == 422
    assert yanit.json()["hata"]["kod"] == "GECERSIZ_ALAN"
    assert _isaret_sayisi(uygulama) == 0


@pytest.mark.parametrize(("kabul", "durum", "yeni"), [(True, "kabul_edildi", 8), (False, "reddedildi", 10)])
def test_karar_ayari_uygular_veya_birakir_ve_isaretleri_siler(
    istemci, uygulama, ogretmen, kabul, durum, yeni
):
    uk_id, ogrenci_id, sorular = _kur(uygulama, ogretmen, [UZUN, UZUN, UZUN])
    _oneri(istemci, uk_id, sorular, ["bos", "bos", "dogru"])

    yanit = _karar(istemci, uk_id, kabul)

    assert yanit.status_code == 200, yanit.text
    assert yanit.json()["durum"] == durum
    assert yanit.json()["ayarlar"]["max_kelime"] == yeni
    assert _max_kelime(uygulama, ogrenci_id) == yeni
    assert _isaret_sayisi(uygulama) == 0


def test_oneri_yokken_kabul_ayari_degistirmez_ama_isaretleri_siler(istemci, uygulama, ogretmen):
    uk_id, ogrenci_id, sorular = _kur(uygulama, ogretmen, [UZUN, UZUN, UZUN])
    _oneri(istemci, uk_id, sorular, ["dogru", "dogru", "dogru"])

    yanit = _karar(istemci, uk_id, True)

    assert yanit.json()["durum"] == "reddedildi"
    assert _max_kelime(uygulama, ogrenci_id) == 10
    assert _isaret_sayisi(uygulama) == 0


def test_isaret_yokken_karar_verilemez(istemci, uygulama, ogretmen):
    uk_id, ogrenci_id, _ = _kur(uygulama, ogretmen, [KISA, KISA, KISA])

    yanit = _karar(istemci, uk_id, True)

    assert yanit.status_code == 409
    assert yanit.json()["hata"]["kod"] == "ISARET_YOK"


def test_baska_ogretmenin_kagidi_404(istemci, uygulama, ogretmen):
    uk_id, _, sorular = _kur(uygulama, ogretmen, [KISA, KISA, KISA])
    _oneri(istemci, uk_id, sorular, ["bos", "bos", "bos"])
    with TestClient(uygulama) as baska:
        _kayit_ol(baska, "baska@ornek.test")

        assert _oneri(baska, uk_id, sorular, ["bos", "bos", "bos"]).status_code == 404
        assert _karar(baska, uk_id, True).status_code == 404
    assert _isaret_sayisi(uygulama) == 3


def test_giris_yapmadan_401(istemci):
    assert _karar(istemci, "yok", True).status_code == 401


def test_ayar_satiri_olmayan_ogrencide_kabul_ayari_olusturur(istemci, uygulama, ogretmen):
    uk_id, ogrenci_id, sorular = _kur(uygulama, ogretmen, [UZUN, UZUN, UZUN])
    with uygulama.state.oturum_fabrikasi() as db:
        db.delete(db.get(OgrenciAyarlari, ogrenci_id))
        db.commit()
    _oneri(istemci, uk_id, sorular, ["bos", "bos", "dogru"])

    yanit = _karar(istemci, uk_id, True)

    assert yanit.status_code == 200, yanit.text
    assert (yanit.json()["durum"], yanit.json()["ayarlar"]["max_kelime"]) == ("kabul_edildi", 8)
    assert _max_kelime(uygulama, ogrenci_id) == 8
