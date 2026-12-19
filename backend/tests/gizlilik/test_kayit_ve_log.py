"""`api_kayitlari` tablosu, `/giden-veri` yanıtı ve günlükler: öğrenci bilgisi yok (FR-61)."""

from __future__ import annotations

import json
import logging

from sqlalchemy import inspect, select

from app.modeller import ApiKaydi

from .conftest import API, OGRENCI_ADI, OGRENCI_SOYADI
from .tarayici import DUZELTME_BASI, yasakli_bul

BELGELENEN_SUTUNLAR = {"id", "ogretmen_id", "amac", "giden_metin", "giden_bayt", "model", "sure_ms", "olusturma"}


def _kayitlar(uygulama) -> list[ApiKaydi]:
    with uygulama.state.oturum_fabrikasi() as db:
        return list(db.scalars(select(ApiKaydi).order_by(ApiKaydi.olusturma)))


def _beklenen_metinler(trafik) -> list[str]:
    """Her gerçek istek için panelde görünmesi gereken metin (görev gövdesi ve varsa düzeltme notu)."""
    metinler = []
    for govde in trafik.govdeler():
        kullanici = govde["messages"][1]["content"]
        metinler.append(kullanici + ("\n" + govde["messages"][2]["content"] if len(govde["messages"]) == 3 else ""))
    return metinler


# --- api_kayitlari --------------------------------------------------------------------------


def test_tabloda_ogrenci_sutunu_yok(uygulama):
    sutunlar = {s["name"] for s in inspect(uygulama.state.motor).get_columns("api_kayitlari")}
    assert sutunlar == BELGELENEN_SUTUNLAR


def test_kayit_gercekten_giden_metinle_ayni(akis, trafik, uygulama):
    """Panelde yazan, dışarı giden metinle birebir aynıdır: eksik de fazla da kayıt yok."""
    kayitlar = _kayitlar(uygulama)
    assert len(kayitlar) == len(trafik.istekler)
    assert sorted(k.giden_metin for k in kayitlar) == sorted(_beklenen_metinler(trafik))
    assert all(k.giden_bayt == len(k.giden_metin.encode("utf-8")) for k in kayitlar)
    assert any(DUZELTME_BASI in k.giden_metin for k in kayitlar)


def test_api_kayitlarinda_ogrenci_bilgisi_yok(akis, uygulama):
    kayitlar = _kayitlar(uygulama)
    assert kayitlar
    for k in kayitlar:
        satir = {sutun: getattr(k, sutun) for sutun in BELGELENEN_SUTUNLAR}
        assert yasakli_bul(json.dumps(satir, ensure_ascii=False, default=str)) == [], k.amac


def test_giden_veri_yaniti_temiz_ve_tam(akis, trafik):
    yanit = akis.istemci.get(f"{API}/giden-veri")
    assert yanit.status_code == 200
    govde = yanit.json()
    assert len(govde["kayitlar"]) == len(trafik.istekler)
    assert govde["toplam_bayt"] == sum(k["giden_bayt"] for k in govde["kayitlar"])
    assert yasakli_bul(yanit.text) == []
    assert all(set(k) == {"zaman", "amac", "giden_metin", "giden_bayt", "model"} for k in govde["kayitlar"])


def test_kontrol_sizdirilmis_kayit_yakalanir(akis, uygulama):
    """Olumlu kontrol: tabloya ad yazılırsa aynı tarama bunu bulur."""
    with uygulama.state.oturum_fabrikasi() as db:
        db.add(ApiKaydi(ogretmen_id=akis.ogretmen_id, amac="uyarlama", giden_metin=f"{OGRENCI_ADI} {OGRENCI_SOYADI}", giden_bayt=1, model="m", sure_ms=1))
        db.commit()
    sizan = [k for k in _kayitlar(uygulama) if yasakli_bul(k.giden_metin)]
    assert len(sizan) == 1
    assert yasakli_bul(akis.istemci.get(f"{API}/giden-veri").text) != []


# --- Günlükler --------------------------------------------------------------------------------


def test_gunluklerde_ogrenci_bilgisi_yok(akis):
    metin = "\n".join(akis.loglar)
    assert yasakli_bul(metin) == []
    # Parola, jeton ve soru metni de günlüğe yazılmamalı.
    assert "gizli-parola" not in metin.lower() and "yanlis-parola" not in metin.lower()


def test_gunluk_toplayicisi_gercekten_kayit_alir(akis):
    """Taramanın boş bir listeyi taramadığının kanıtı: akış sırasında gerçek kayıtlar toplandı."""
    assert len(akis.loglar) > 5
    assert any("llm.ornek.test" in satir for satir in akis.loglar)  # httpx, sağlayıcı çağrısını günlüğe yazar
    assert any("WARNING" in satir or "ERROR" in satir or "INFO" in satir for satir in akis.loglar)


def test_kontrol_gunluge_yazilan_ad_yakalanir(akis):
    logging.getLogger("gizlilik.kontrol").warning("Öğrenci %s %s kaydedildi", OGRENCI_ADI, OGRENCI_SOYADI)
    assert yasakli_bul("\n".join(akis.loglar)) != []


def test_kontrol_istisna_dokumundeki_ad_yakalanir(akis):
    try:
        raise ValueError(f"{OGRENCI_ADI} bulunamadı")
    except ValueError:
        logging.getLogger("gizlilik.kontrol").exception("beklenmeyen hata")
    assert yasakli_bul("\n".join(akis.loglar)) != []
