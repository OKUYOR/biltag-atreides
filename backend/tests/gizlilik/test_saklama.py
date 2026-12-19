"""Süresi dolan özgün dosyalar ve silinen öğrencinin BEP belgesi diskte kalmaz (FR-06, FR-14)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select

from app.girdi import saklama
from app.modeller import BepBelgesi, Kagit, Soru, UyarlanmisKagit, UyarlanmisSoru, simdi_utc
from app.ogrenci import bep as bep_modulu

from .conftest import API, BEP_ISARETI


def _dosyalar(klasor) -> list[str]:
    return sorted(str(p.relative_to(klasor)) for p in klasor.rglob("*") if p.is_file()) if klasor.exists() else []


def _say(db, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def test_ozgun_dosya_en_cok_24_saat_tutulur(akis, uygulama):
    with uygulama.state.oturum_fabrikasi() as db:
        for kagit in db.scalars(select(Kagit)):
            assert kagit.ozgun_silinme is not None
            assert kagit.ozgun_silinme - simdi_utc() <= timedelta(hours=24)


def test_suresi_dolmayan_ozgun_silinmez(akis, uygulama, ayarlar):
    """Olumsuz kontrol: süre dolmadan temizlik hiçbir şey silmez."""
    ozgun = ayarlar.veri_klasoru / saklama.OZGUN_KLASORU
    once = _dosyalar(ozgun)
    assert any(d.endswith("ozgun.docx") for d in once) and any(d.endswith("ozgun.pdf") for d in once)
    with uygulama.state.oturum_fabrikasi() as db:
        assert saklama.suresi_dolanlari_sil(db, ayarlar.veri_klasoru) == 0
    assert _dosyalar(ozgun) == once


def test_suresi_dolunca_ozgun_ve_sayfalar_silinir_metinler_kalir(akis, uygulama, ayarlar):
    ozgun = ayarlar.veri_klasoru / saklama.OZGUN_KLASORU
    once = _dosyalar(ozgun)
    assert any(d.endswith(".png") for d in once) and any(d.endswith("word-eslesme.json") for d in once)

    with uygulama.state.oturum_fabrikasi() as db:
        soru_sayisi, uyarlanmis = _say(db, Soru), _say(db, UyarlanmisSoru)
        silinen = saklama.suresi_dolanlari_sil(db, ayarlar.veri_klasoru, simdi=simdi_utc() + timedelta(hours=25))
        assert silinen == 2

    assert _dosyalar(ozgun) == []  # özgün dosya, sayfa görüntüleri ve Word eşlemesi gitti
    with uygulama.state.oturum_fabrikasi() as db:
        for kagit in db.scalars(select(Kagit)):
            assert kagit.ozgun_yol is None and kagit.sayfalar is None
        # Metinler ve uyarlamalar kalır.
        assert _say(db, Soru) == soru_sayisi and _say(db, UyarlanmisSoru) == uyarlanmis

    assert akis.istemci.get(f"{API}/kagitlar/{akis.pdf_kagit_id}/sayfalar/1").status_code == 410
    assert akis.istemci.get(f"{API}/uyarlanmis-kagitlar/{akis.docx_uk_id}/word").status_code == 410
    assert akis.istemci.get(f"{API}/uyarlanmis-kagitlar/{akis.pdf_uk_id}/baski").status_code == 200


def test_ogrenci_silinince_bep_dosyasi_diskte_kalmaz(akis, uygulama, ayarlar):
    bep_klasoru = ayarlar.veri_klasoru / bep_modulu.BEP_KLASORU
    (dosya,) = _dosyalar(bep_klasoru)
    # Diskteki belge düz okunamaz; indirince aynısı gelir.
    assert BEP_ISARETI.encode() not in (bep_klasoru / dosya).read_bytes()
    assert akis.istemci.get(f"{API}/ogrenciler/{akis.ogrenci_id}/bep").content == akis.bep_icerik

    assert akis.istemci.delete(f"{API}/ogrenciler/{akis.ogrenci_id}").status_code == 204

    assert _dosyalar(bep_klasoru) == []
    with uygulama.state.oturum_fabrikasi() as db:
        assert _say(db, BepBelgesi) == 0
        assert _say(db, UyarlanmisKagit) == 0 and _say(db, UyarlanmisSoru) == 0  # ayarlar ve uyarlamalar da gitti
        assert _say(db, Kagit) == 2 and _say(db, Soru) > 0  # öğretmenin kendi kâğıtları kalır
    assert akis.istemci.get(f"{API}/ogrenciler/{akis.ogrenci_id}/bep").status_code == 404
    assert akis.istemci.get(f"{API}/uyarlanmis-kagitlar/{akis.docx_uk_id}/word").status_code == 404
