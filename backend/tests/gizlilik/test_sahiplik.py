"""Her uç için sahiplik: girişsiz 401, başka öğretmenin kaydı 404 ve hiçbir şey değişmez.

Tablo elle yazılır ve rota listesiyle eşitliği denetlenir: yeni bir uç eklenirse, biri onu
bu tabloya yazıp sınıflandırana kadar test kırılır. (Rota listesi OpenAPI şemasından alınır.)
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.modeller import ApiKaydi, BepBelgesi, Kagit, Ogrenci, Soru, UyarlanmisKagit, UyarlanmisSoru

from .conftest import API, ATLANAN, SORU_1, SORU_2, _docx_kagidi

HERKESE_ACIK = {
    ("POST", f"{API}/hesap/kayit"),
    ("POST", f"{API}/hesap/giris"),
    ("POST", f"{API}/hesap/cikis"),  # girişsiz de 204: çerezi siler, tekrar çağrılabilir (docs/11)
}
# (yöntem, yol) -> istek gövdesi türü. None: gövde yok.
TABLO = {
    ("GET", f"{API}/hesap/ben"): None,
    ("GET", f"{API}/kagitlar"): None,
    ("POST", f"{API}/kagitlar"): "kagit",
    ("PUT", f"{API}/kagitlar/{{kagit_id}}/sorular"): "sorular",
    ("GET", f"{API}/kagitlar/{{kagit_id}}/sayfalar/{{no}}"): None,
    ("GET", f"{API}/kagitlar/{{kagit_id}}"): None,
    ("POST", f"{API}/kagitlar/{{kagit_id}}/uyarla"): "uyarla",
    ("GET", f"{API}/ogrenciler"): None,
    ("POST", f"{API}/ogrenciler"): "ogrenci",
    ("GET", f"{API}/ogrenciler/{{ogrenci_id}}"): None,
    ("PATCH", f"{API}/ogrenciler/{{ogrenci_id}}"): "ogrenci_duzenle",
    ("DELETE", f"{API}/ogrenciler/{{ogrenci_id}}"): None,
    ("PUT", f"{API}/ogrenciler/{{ogrenci_id}}/ayarlar"): "ayarlar",
    ("POST", f"{API}/ogrenciler/{{ogrenci_id}}/bep"): "bep",
    ("GET", f"{API}/ogrenciler/{{ogrenci_id}}/bep"): None,
    ("DELETE", f"{API}/ogrenciler/{{ogrenci_id}}/bep"): None,
    ("PATCH", f"{API}/uyarlanmis-sorular/{{us_id}}"): "elle",
    ("POST", f"{API}/uyarlanmis-sorular/{{us_id}}/yeniden-uret"): None,
    ("POST", f"{API}/uyarlanmis-sorular/{{us_id}}/asli-kullan"): None,
    ("POST", f"{API}/uyarlanmis-kagitlar/{{uk_id}}/onay"): None,
    ("POST", f"{API}/uyarlanmis-kagitlar/{{uk_id}}/cozum/oneri"): "oneri",
    ("POST", f"{API}/uyarlanmis-kagitlar/{{uk_id}}/cozum/oneri/karar"): "oneri_karar",
    ("GET", f"{API}/uyarlanmis-kagitlar/{{uk_id}}/baski"): None,
    ("GET", f"{API}/uyarlanmis-kagitlar/{{uyarlanmis_kagit_id}}/word"): None,
    ("GET", f"{API}/giden-veri"): None,
}
AYAR = {"max_kelime": 6, "yazi_tipi": "arial", "punto": 14, "renkli_hece": False, "opendyslexic": False}


def _rotalar(uygulama) -> set[tuple[str, str]]:
    yollar = uygulama.openapi()["paths"]
    return {(y.upper(), yol) for yol, yontemler in yollar.items() for y in yontemler}


def _kimlikler(akis, *, rastgele: bool = False, yol: str = "") -> dict:
    if rastgele:
        return {k: str(uuid.uuid4()) for k in ("kagit_id", "ogrenci_id", "uk_id", "uyarlanmis_kagit_id", "us_id")} | {"no": 1}
    return {
        # Word kâğıdının sayfa görüntüsü yoktur; sayfa ucu için PDF kâğıdı kullanılır.
        "kagit_id": akis.pdf_kagit_id if "/sayfalar/" in yol else akis.docx_kagit_id,
        "ogrenci_id": akis.ogrenci_id,
        "uk_id": akis.docx_uk_id,
        "uyarlanmis_kagit_id": akis.docx_uk_id,
        "us_id": akis.uyarlanmis_soru_id,
        "no": 1,
    }


def _govde(tur: str | None, akis, ids: dict) -> dict:
    if tur is None:
        return {}
    return {
        "kagit": {"files": {"dosya": ("odev.docx", _docx_kagidi())}, "data": {"baslik": "Başka kâğıt", "sinif": "3"}},
        "sorular": {"json": {"sorular": [{"id": s, "asil_metin": "Değiştirilmiş metin", "atla": False} for s in akis.soru_idleri]}},
        "uyarla": {"json": {"ogrenci_idleri": [ids["ogrenci_id"]]}},
        "ogrenci": {"json": {"ad": "Yeni Öğrenci", "sinif": 3}},
        "ogrenci_duzenle": {"json": {"ad": "Değiştirilmiş Ad", "sinif": 2}},
        "ayarlar": {"json": AYAR},
        "bep": {"files": {"dosya": ("bep.pdf", b"%PDF-1.4\n%%EOF")}},
        "elle": {"json": {"cumleler": ["Değiştirilmiş cümle."]}},
        "oneri": {"json": {"isaretler": [{"soru_id": akis.soru_idleri[0], "sonuc": "bos"}]}},
        "oneri_karar": {"json": {"kabul": True}},
    }[tur]


def _gonder(istemci, yontem: str, sablon: str, tur: str | None, akis, ids: dict):
    return istemci.request(yontem, sablon.format(**ids), **_govde(tur, akis, ids))


def _durum(akis, uygulama) -> dict:
    """Sahibin verisinin anlık görüntüsü: yanıtlar, bayt içerikleri ve tablo satır sayıları."""
    istemci = akis.istemci
    with uygulama.state.oturum_fabrikasi() as db:
        sayilar = {m.__tablename__: db.scalar(select(func.count()).select_from(m)) for m in (Ogrenci, BepBelgesi, Kagit, Soru, UyarlanmisKagit, UyarlanmisSoru, ApiKaydi)}
        metinler = sorted(s.asil_metin for s in db.scalars(select(Soru)))
        cumleler = sorted(u.metin for u in db.scalars(select(UyarlanmisSoru)))
    return {
        "ogrenciler": istemci.get(f"{API}/ogrenciler").json(),
        "docx": istemci.get(f"{API}/kagitlar/{akis.docx_kagit_id}").json(),
        "pdf": istemci.get(f"{API}/kagitlar/{akis.pdf_kagit_id}").json(),
        "bep": istemci.get(f"{API}/ogrenciler/{akis.ogrenci_id}/bep").content,
        "word": istemci.get(f"{API}/uyarlanmis-kagitlar/{akis.docx_uk_id}/word").status_code,
        "sayilar": sayilar,
        "metinler": metinler,
        "cumleler": cumleler,
    }


@pytest.fixture
def baska(uygulama):
    with TestClient(uygulama) as istemci:
        yanit = istemci.post(f"{API}/hesap/kayit", json={"ad": "Başka Öğretmen", "eposta": "baska.ogretmen@ornek.test", "parola": "Baska-Parola-48213"})
        assert yanit.status_code == 201, yanit.text
        yield istemci


# --- Tablo ve rota listesi -------------------------------------------------------------------


def test_tablo_butun_rotalari_kapsar(uygulama):
    """Yeni uç eklenip tabloya yazılmazsa bu test kırılır; sahiplik testi atlanamaz."""
    rotalar = _rotalar(uygulama)
    assert rotalar - HERKESE_ACIK == set(TABLO), (
        f"tabloda olmayan uç: {sorted(rotalar - HERKESE_ACIK - set(TABLO))}; "
        f"artık olmayan uç: {sorted(set(TABLO) - (rotalar - HERKESE_ACIK))}"
    )


# --- Girişsiz: 401 ---------------------------------------------------------------------------


def test_girissiz_her_uc_401(akis, uygulama):
    cerezsiz = TestClient(uygulama)
    ids = _kimlikler(akis)
    sorunlar = []
    for (yontem, sablon), tur in TABLO.items():
        yanit = _gonder(cerezsiz, yontem, sablon, tur, akis, ids)
        if yanit.status_code != 401 or yanit.json().get("hata", {}).get("kod") != "GIRIS_GEREKLI":
            sorunlar.append((yontem, sablon, yanit.status_code, yanit.text[:80]))
    assert sorunlar == []


# --- Başka öğretmen: 404 ---------------------------------------------------------------------


def test_sahibi_olan_ucta_sahip_calisir(akis):
    """Olumlu kontrol: aynı istekler sahibi için başarılı; 404, bozuk kimlikten kaynaklanmıyor."""
    for yontem, sablon in (
        ("GET", f"{API}/ogrenciler/{{ogrenci_id}}"),
        ("GET", f"{API}/ogrenciler/{{ogrenci_id}}/bep"),
        ("GET", f"{API}/kagitlar/{{kagit_id}}"),
        ("GET", f"{API}/kagitlar/{{kagit_id}}/sayfalar/{{no}}"),
        ("GET", f"{API}/uyarlanmis-kagitlar/{{uk_id}}/baski"),
        ("GET", f"{API}/uyarlanmis-kagitlar/{{uyarlanmis_kagit_id}}/word"),
    ):
        yanit = _gonder(akis.istemci, yontem, sablon, None, akis, _kimlikler(akis, yol=sablon))
        assert yanit.status_code == 200, (sablon, yanit.status_code, yanit.text[:80])


def test_baska_ogretmenin_kaydi_her_ucta_404_ve_hicbir_sey_degismez(akis, baska, uygulama):
    once = _durum(akis, uygulama)
    sorunlar = []
    for (yontem, sablon), tur in TABLO.items():
        if "{" not in sablon:
            continue
        yanit = _gonder(baska, yontem, sablon, tur, akis, _kimlikler(akis, yol=sablon))
        rastgele = _gonder(baska, yontem, sablon, tur, akis, _kimlikler(akis, rastgele=True))
        # Var olmayan kayıtla aynı yanıt: kaydın var olduğu belli olmaz.
        if yanit.status_code != 404 or yanit.json() != rastgele.json() or yanit.json()["hata"]["kod"] != "BULUNAMADI":
            sorunlar.append((yontem, sablon, yanit.status_code, yanit.text[:80]))
    assert sorunlar == []
    assert _durum(akis, uygulama) == once


def test_baska_ogretmenin_listeleri_bos(akis, baska):
    assert baska.get(f"{API}/ogrenciler").json() == {"ogrenciler": []}
    assert baska.get(f"{API}/kagitlar").json() == {"kagitlar": []}
    veri = baska.get(f"{API}/giden-veri").json()
    assert veri["kayitlar"] == [] and veri["toplam_bayt"] == 0


# --- Gövdedeki kimlikler ---------------------------------------------------------------------


def test_baskasinin_ogrencisiyle_uyarlama_baslatilamaz(akis, baska, trafik, uygulama):
    """Kimlik yolda değil gövdede gelir: kendi kâğıdına başkasının öğrencisini seçemez, LLM'e de bir şey gitmez."""
    yukleme = baska.post(f"{API}/kagitlar", files={"dosya": ("odev.docx", _docx_kagidi())}, data={"baslik": "Benim kâğıdım", "sinif": "3"})
    assert yukleme.status_code == 201, yukleme.text
    kagit = yukleme.json()
    sorular = [{"id": s["id"], "asil_metin": s["asil_metin"], "atla": s["asil_metin"] == ATLANAN} for s in kagit["sorular"]]
    assert baska.put(f"{API}/kagitlar/{kagit['kagit']['id']}/sorular", json={"sorular": sorular}).status_code == 200

    once = len(trafik.istekler)
    yanit = baska.post(f"{API}/kagitlar/{kagit['kagit']['id']}/uyarla", json={"ogrenci_idleri": [akis.ogrenci_id]})
    assert yanit.status_code == 404 and yanit.json()["hata"]["kod"] == "BULUNAMADI"
    assert len(trafik.istekler) == once
    with uygulama.state.oturum_fabrikasi() as db:
        assert db.scalar(select(func.count()).select_from(UyarlanmisKagit).where(UyarlanmisKagit.kagit_id == kagit["kagit"]["id"])) == 0
    # Sahibinin kâğıdı başkasının kimliğiyle değişmedi ve metinleri yerinde.
    assert SORU_1 in {s["asil_metin"] for s in akis.istemci.get(f"{API}/kagitlar/{akis.docx_kagit_id}").json()["sorular"]}
    assert SORU_2 in {s["asil_metin"] for s in akis.istemci.get(f"{API}/kagitlar/{akis.docx_kagit_id}").json()["sorular"]}
