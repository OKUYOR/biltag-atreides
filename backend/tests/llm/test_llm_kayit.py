"""Kayıttan oynatma (issue #10): gerçek yanıtlar dosyaya yazılır, internetsiz oradan okunur."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from app.ayarlar import Ayarlar
from app.llm import (
    KayitSaglayici,
    LlmIstegi,
    LlmUlasilamadi,
    LlmZamanAsimi,
    OpenAiUyumluSaglayici,
    SahteSaglayici,
    saglayici_olustur,
)
from app.uyarlama.hat import uretim_bilgisi
from app.uyarlama.kayit import KayitliSaglayici
from app.uyarlama.soru import islem_cikar, soru_uyarla

CEVIZ = "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"
CEVIZ_CUMLELERI = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]


def _istek(**degisen) -> LlmIstegi:
    alanlar = {"amac": "uyarlama", "sistem": "kurallar", "kullanici": "soru"}
    alanlar.update(degisen)
    return LlmIstegi(**alanlar)


def _gercek(yanitlar, model: str = "ornek-model") -> SahteSaglayici:
    """Kaydedilen "gerçek" sağlayıcının yerine geçer."""
    return SahteSaglayici(yanitlar, ad="ornek", model=model)


@pytest.fixture
def dosya(tmp_path):
    return tmp_path / "llm_kayit.json"


def _ayarlar(dosya, saglayici: str = "kayit", **digerleri) -> Ayarlar:
    return Ayarlar(LLM_SAGLAYICI=saglayici, VERI_KLASORU=str(dosya.parent), **digerleri)


def test_kaydedilen_yanit_internetsiz_ayni_istege_geri_doner(dosya):
    kaydeden = KayitSaglayici(dosya, ic=_gercek(["yanıt"]))
    assert kaydeden.tamamla(_istek()) == "yanıt"
    assert (kaydeden.ad, kaydeden.model, kaydeden.oynatim) == ("ornek", "ornek-model", False)

    oynatan = KayitSaglayici(dosya)

    assert oynatan.tamamla(_istek()) == "yanıt"
    assert (oynatan.ad, oynatan.model, oynatan.oynatim) == ("kayit", "ornek-model", True)


@pytest.mark.parametrize(
    "degisen",
    [{"amac": "islem_cikarma"}, {"sistem": "yeni kurallar"}, {"kullanici": "başka"}, {"duzeltme": "düzelt"}],
)
def test_kayitta_olmayan_istek_ulasilamadi_hatasi_verir(dosya, degisen):
    KayitSaglayici(dosya, ic=_gercek(["yanıt"])).tamamla(_istek())

    with pytest.raises(LlmUlasilamadi, match="Kayıtta"):
        KayitSaglayici(dosya).tamamla(_istek(**degisen))


def test_basarisiz_cagri_kaydedilmez(dosya):
    kaydeden = KayitSaglayici(dosya, ic=_gercek([LlmZamanAsimi("zaman aşımı")]))

    with pytest.raises(LlmZamanAsimi):
        kaydeden.tamamla(_istek())

    assert not dosya.exists()


def test_ayni_istegin_yanitlari_sirayla_oynatilir(dosya):
    """Aynı ayarlı iki öğrenci aynı isteği gönderir; iki yanıt da saklanır."""
    kaydeden = KayitSaglayici(dosya, ic=_gercek(["bir", "iki"]))
    kaydeden.tamamla(_istek())
    kaydeden.tamamla(_istek())

    oynatan = KayitSaglayici(dosya)

    assert [oynatan.tamamla(_istek()) for _ in range(3)] == ["bir", "iki", "bir"]


def test_yeniden_kayit_eski_yaniti_degistirir(dosya):
    KayitSaglayici(dosya, ic=_gercek(["eski"])).tamamla(_istek())
    KayitSaglayici(dosya, ic=_gercek(["diğer"])).tamamla(_istek(kullanici="öteki soru"))
    KayitSaglayici(dosya, ic=_gercek(["yeni"])).tamamla(_istek())

    oynatan = KayitSaglayici(dosya)

    assert [oynatan.tamamla(_istek()) for _ in range(2)] == ["yeni", "yeni"]
    assert oynatan.tamamla(_istek(kullanici="öteki soru")) == "diğer"


def test_model_degisince_eski_kayit_atilir(dosya):
    """Ekrandaki model adı kayıttaki her yanıt için doğru kalsın."""
    KayitSaglayici(dosya, ic=_gercek(["eski"], model="eski-model")).tamamla(_istek())
    KayitSaglayici(dosya, ic=_gercek(["yeni"], model="yeni-model")).tamamla(
        _istek(kullanici="öteki soru")
    )

    oynatan = KayitSaglayici(dosya)

    assert oynatan.model == "yeni-model"
    with pytest.raises(LlmUlasilamadi):
        oynatan.tamamla(_istek())


def test_es_zamanli_cagrilarin_hepsi_kaydedilir(dosya):
    kaydeden = KayitSaglayici(dosya, ic=SahteSaglayici(yanitla=lambda i: i.kullanici, ad="o", model="m"))
    with ThreadPoolExecutor(max_workers=8) as havuz:
        list(havuz.map(lambda n: kaydeden.tamamla(_istek(kullanici=str(n))), range(40)))

    oynatan = KayitSaglayici(dosya)

    assert [oynatan.tamamla(_istek(kullanici=str(n))) for n in range(40)] == [str(n) for n in range(40)]


@pytest.mark.parametrize("icerik", [None, "bozuk json{", "[]", '{"surum": 1}'])
def test_kayit_dosyasi_yoksa_veya_bozuksa_saglayici_kurulamaz(dosya, icerik):
    if icerik is not None:
        dosya.write_text(icerik, encoding="utf-8")

    with pytest.raises(LlmUlasilamadi, match="[Kk]ayıt"):
        saglayici_olustur(_ayarlar(dosya))


def test_kayit_saglayicisi_adres_model_ve_anahtar_istemez(dosya):
    KayitSaglayici(dosya, ic=_gercek(["yanıt"])).tamamla(_istek())

    saglayici = saglayici_olustur(_ayarlar(dosya))

    assert isinstance(saglayici, KayitSaglayici)
    assert saglayici.ic is None  # arkasında HTTP istemcisi yok
    assert saglayici.tamamla(_istek()) == "yanıt"


def test_kayit_dosyasi_ayari_gercek_saglayiciyi_kaydediciyle_sarar(tmp_path, monkeypatch):
    hedef = tmp_path / "alt" / "kayit.json"
    monkeypatch.setenv("LLM_KAYIT_DOSYASI", str(hedef))

    saglayici = saglayici_olustur(
        Ayarlar(LLM_SAGLAYICI="ornek", LLM_TABAN_ADRES="https://llm.ornek.test/v1", LLM_MODEL="m")
    )

    assert isinstance(saglayici, KayitSaglayici)
    assert isinstance(saglayici.ic, OpenAiUyumluSaglayici)
    assert saglayici.dosya == hedef
    saglayici.kapat()


def test_kayit_dosyasi_ayari_yoksa_gercek_saglayici_sarilmaz():
    saglayici = saglayici_olustur(
        Ayarlar(LLM_SAGLAYICI="ornek", LLM_TABAN_ADRES="https://llm.ornek.test/v1", LLM_MODEL="m")
    )

    assert isinstance(saglayici, OpenAiUyumluSaglayici)
    saglayici.kapat()


def test_uretim_bilgisi_kayittan_oynatildigini_ve_kaydeden_modeli_gosterir(dosya):
    KayitSaglayici(dosya, ic=_gercek(["yanıt"])).tamamla(_istek())
    durum = SimpleNamespace(ayarlar=_ayarlar(dosya, LLM_MODEL="ayardaki-model"), llm_saglayici=None)

    assert uretim_bilgisi(durum) == {"saglayici": "kayit", "model": "ornek-model"}


def test_kayittan_oynatilan_cagri_disari_giden_veriye_yazilmaz(dosya):
    """Sunucudan hiçbir şey çıkmadı; "giden veri" paneli çıkmış gibi göstermez."""
    KayitSaglayici(dosya, ic=_gercek(["yanıt"])).tamamla(_istek())
    kayitli = KayitliSaglayici(KayitSaglayici(dosya))

    assert kayitli.tamamla(_istek()) == "yanıt"
    assert kayitli.kayitlari_al() == []


def test_ceviz_sorusu_kayittan_bastan_sona_calisir(dosya):
    def model(istek: LlmIstegi) -> str:
        if istek.amac == "uyarlama":
            return json.dumps({"cumleler": CEVIZ_CUMLELERI}, ensure_ascii=False)
        return json.dumps({"islem": "48 - 15", "soru_hedefi": "kalan ceviz", "cozulebilir": True})

    def calistir(saglayici):
        asil = islem_cikar(saglayici, CEVIZ).ifade
        return soru_uyarla(saglayici, CEVIZ, None, 10, asil)

    canli = calistir(KayitSaglayici(dosya, ic=SahteSaglayici(yanitla=model, ad="o", model="m")))
    oynatilan = calistir(saglayici_olustur(_ayarlar(dosya)))

    assert oynatilan == canli
    assert (oynatilan["durum"], oynatilan["cevap"]) == ("gecti", "33")
