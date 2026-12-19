"""LLM arayüzü: sahte sağlayıcı, ayardan sağlayıcı kurma ve OpenAI uyumlu HTTP sağlayıcısı.

Testler internete çıkmaz; HTTP sağlayıcısı httpx.MockTransport ile denenir.
"""

from __future__ import annotations

import json

import httpx
import pytest

from app.ayarlar import Ayarlar
from app.uyarlama.kayit import KayitliSaglayici
from app.llm import (
    KayitSaglayici,
    LlmGecersizYanit,
    LlmIstegi,
    LlmUlasilamadi,
    LlmZamanAsimi,
    OpenAiUyumluSaglayici,
    SahteSaglayici,
    saglayici_olustur,
)

# Uydurma değer: gerçek bir anahtar değildir. Sızmadığını denetlemek için kullanılır.
SAHTE_ANAHTAR = "sahte-anahtar-123"
TABAN = "https://llm.ornek.test/v1"


def _istek(**degisen) -> LlmIstegi:
    alanlar = {"amac": "uyarlama", "sistem": "kurallar", "kullanici": '{"gorev": "uyarlama"}'}
    alanlar.update(degisen)
    return LlmIstegi(**alanlar)


def _openai_yaniti(icerik: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": icerik}}]}


def _saglayici(isleyici, anahtar: str = SAHTE_ANAHTAR, bekle=lambda sn: None) -> OpenAiUyumluSaglayici:
    return OpenAiUyumluSaglayici(
        "ornek", TABAN, "ornek-model", anahtar, transport=httpx.MockTransport(isleyici), bekle=bekle
    )


# --- Sahte sağlayıcı -------------------------------------------------------


def test_sahte_saglayici_yanitlari_sirayla_doner_ve_istekleri_kaydeder():
    sahte = SahteSaglayici(["bir", "iki"])
    birinci, ikinci = _istek(kullanici="a"), _istek(kullanici="b")

    assert sahte.tamamla(birinci) == "bir"
    assert sahte.tamamla(ikinci) == "iki"
    assert sahte.istekler == [birinci, ikinci]


def test_sahte_saglayici_listedeki_hatayi_firlatir():
    sahte = SahteSaglayici([LlmZamanAsimi("zaman aşımı")])
    with pytest.raises(LlmZamanAsimi):
        sahte.tamamla(_istek())
    assert len(sahte.istekler) == 1


def test_sahte_saglayici_fonksiyonla_yanit_verebilir():
    sahte = SahteSaglayici(yanitla=lambda istek: istek.amac)
    assert sahte.tamamla(_istek(amac="islem_cikarma")) == "islem_cikarma"


def test_sahte_saglayicinin_yaniti_bitince_test_acikca_kalir():
    sahte = SahteSaglayici([])
    with pytest.raises(AssertionError, match="yanıtı kalmadı"):
        sahte.tamamla(_istek())


# --- Ayardan sağlayıcı kurma -----------------------------------------------


def test_ayardan_openai_uyumlu_saglayici_kurulur():
    ayarlar = Ayarlar(
        LLM_SAGLAYICI="ornek",
        LLM_TABAN_ADRES=TABAN,
        LLM_MODEL="ornek-model",
        LLM_ANAHTAR=SAHTE_ANAHTAR,
    )
    saglayici = saglayici_olustur(ayarlar)

    assert isinstance(saglayici, OpenAiUyumluSaglayici)
    assert saglayici.ad == "ornek"
    assert saglayici.model == "ornek-model"


def test_ayar_verilmezse_ortam_degiskenleri_okunur(monkeypatch):
    monkeypatch.setenv("LLM_SAGLAYICI", "ortam")
    monkeypatch.setenv("LLM_TABAN_ADRES", TABAN)
    monkeypatch.setenv("LLM_MODEL", "ortam-model")
    monkeypatch.setenv("LLM_ANAHTAR", SAHTE_ANAHTAR)

    saglayici = saglayici_olustur()

    assert (saglayici.ad, saglayici.model) == ("ortam", "ortam-model")


@pytest.mark.parametrize(
    ("alan", "beklenen"),
    [("LLM_SAGLAYICI", "LLM_SAGLAYICI"), ("LLM_TABAN_ADRES", "LLM_TABAN_ADRES"), ("LLM_MODEL", "LLM_MODEL")],
)
def test_eksik_ayar_acik_hata_verir(alan, beklenen):
    alanlar = {"LLM_SAGLAYICI": "ornek", "LLM_TABAN_ADRES": TABAN, "LLM_MODEL": "ornek-model"}
    alanlar[alan] = "  "
    with pytest.raises(LlmUlasilamadi, match=beklenen):
        saglayici_olustur(Ayarlar(**alanlar))


# --- OpenAI uyumlu HTTP sağlayıcısı ----------------------------------------


def test_istek_chat_completions_ucuna_dogru_govdeyle_gider():
    gelenler: list[httpx.Request] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        gelenler.append(istek)
        return httpx.Response(200, json=_openai_yaniti('{"cumleler": ["Bir."]}'))

    saglayici = _saglayici(isleyici)
    yanit = saglayici.tamamla(_istek(sistem="S", kullanici="K", sicaklik=0.3))

    assert yanit == '{"cumleler": ["Bir."]}'
    (istek,) = gelenler
    assert istek.method == "POST"
    assert str(istek.url) == f"{TABAN}/chat/completions"
    assert istek.headers["authorization"] == f"Bearer {SAHTE_ANAHTAR}"
    govde = json.loads(istek.content)
    assert govde == {
        "model": "ornek-model",
        "messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "K"}],
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
    }


def test_duzeltme_notu_ayri_bir_kullanici_mesaji_olarak_gider():
    gelenler: list[httpx.Request] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        gelenler.append(istek)
        return httpx.Response(200, json=_openai_yaniti("{}"))

    _saglayici(isleyici).tamamla(_istek(sistem="S", kullanici="K", duzeltme="D"))

    mesajlar = json.loads(gelenler[0].content)["messages"]
    assert mesajlar[1:] == [{"role": "user", "content": "K"}, {"role": "user", "content": "D"}]


def test_taban_adresin_sonundaki_egik_cizgi_sorun_olmaz():
    gelenler: list[httpx.Request] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        gelenler.append(istek)
        return httpx.Response(200, json=_openai_yaniti("{}"))

    saglayici = OpenAiUyumluSaglayici(
        "ornek", TABAN + "/", "m", "", transport=httpx.MockTransport(isleyici)
    )
    saglayici.tamamla(_istek())

    assert str(gelenler[0].url) == f"{TABAN}/chat/completions"


def test_anahtar_bossa_yetki_basligi_gonderilmez():
    gelenler: list[httpx.Request] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        gelenler.append(istek)
        return httpx.Response(200, json=_openai_yaniti("{}"))

    _saglayici(isleyici, anahtar="").tamamla(_istek())

    assert "authorization" not in gelenler[0].headers


def test_zaman_asimi_LlmZamanAsimi_olur():
    def isleyici(istek: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("zaman aşımı", request=istek)

    with pytest.raises(LlmZamanAsimi):
        _saglayici(isleyici).tamamla(_istek())


def test_baglanti_kurulamazsa_LlmUlasilamadi_olur():
    def isleyici(istek: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("bağlantı yok", request=istek)

    with pytest.raises(LlmUlasilamadi):
        _saglayici(isleyici).tamamla(_istek())


@pytest.mark.parametrize("durum", [401, 403, 404, 400])
def test_istegi_reddeden_api_LlmUlasilamadi_olur_ve_anahtar_hata_metninde_yoktur(durum):
    def isleyici(istek: httpx.Request) -> httpx.Response:
        return httpx.Response(durum, json={"error": {"message": f"anahtar {SAHTE_ANAHTAR} geçersiz"}})

    with pytest.raises(LlmUlasilamadi) as hata:
        _saglayici(isleyici).tamamla(_istek())

    assert str(durum) in str(hata.value)
    assert SAHTE_ANAHTAR not in str(hata.value)


@pytest.mark.parametrize("durum", [429, 500, 503])
def test_hiz_siniri_ve_sunucu_hatasi_bir_basarisiz_deneme_sayilir(durum):
    def isleyici(istek: httpx.Request) -> httpx.Response:
        return httpx.Response(durum, text="meşgul")

    with pytest.raises(LlmGecersizYanit):
        _saglayici(isleyici).tamamla(_istek())


@pytest.mark.parametrize(
    "yanit",
    [
        httpx.Response(200, text="json değil"),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
        httpx.Response(200, json=_openai_yaniti("   ")),
    ],
)
def test_beklenmeyen_api_yaniti_LlmGecersizYanit_olur(yanit):
    with pytest.raises(LlmGecersizYanit):
        _saglayici(lambda istek: yanit).tamamla(_istek())


def test_anahtar_repr_icinde_gorunmez():
    saglayici = _saglayici(lambda istek: httpx.Response(200, json=_openai_yaniti("{}")))
    assert SAHTE_ANAHTAR not in repr(saglayici)
    assert "ornek-model" in repr(saglayici)


def test_400_hatasi_anahtari_da_denetletir():
    """Bazı sağlayıcılar (ör. Gemini) geçersiz anahtara 401 yerine 400 döner."""
    saglayici = _saglayici(lambda istek: httpx.Response(400, json={"error": "API key not valid"}))

    with pytest.raises(LlmUlasilamadi, match="anahtar"):
        saglayici.tamamla(_istek())


# --- Hız sınırı: bekleyip yeniden deneme -------------------------------------


def _sirayla(*yanitlar):
    """Sırayla verilen yanıtları döndüren işleyici ve gelen istek sayacı."""
    kalan, gelen = list(yanitlar), []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        gelen.append(istek)
        return kalan.pop(0) if len(kalan) > 1 else kalan[0]

    return isleyici, gelen


def _tamam() -> httpx.Response:
    return httpx.Response(200, json=_openai_yaniti('{"a": 1}'))


@pytest.mark.parametrize("durum", [429, 503])
def test_hiz_siniri_veya_yogunlukta_bekleyip_yeniden_dener(durum):
    isleyici, gelen = _sirayla(httpx.Response(durum), httpx.Response(durum), _tamam())
    beklemeler = []
    saglayici = _saglayici(isleyici, bekle=beklemeler.append)

    assert saglayici.tamamla(_istek()) == '{"a": 1}'
    assert len(gelen) == 3
    assert beklemeler == [2.0, 4.0]
    assert saglayici.beklenen_sure == 6.0


@pytest.mark.parametrize(
    "yanit",
    [
        httpx.Response(429, headers={"Retry-After": "7"}),
        # Gemini süreyi gövdede verir
        httpx.Response(429, json=[{"error": {"details": [{"retryDelay": "7s"}]}}]),
    ],
)
def test_saglayicinin_soyledigi_sure_kadar_bekler(yanit):
    isleyici, _ = _sirayla(yanit, _tamam())
    beklemeler = []

    _saglayici(isleyici, bekle=beklemeler.append).tamamla(_istek())

    assert beklemeler == [7.0]


def test_sinir_hic_acilmazsa_toplam_bekleme_sinirli_kalir():
    isleyici, gelen = _sirayla(httpx.Response(429))
    beklemeler = []

    with pytest.raises(LlmGecersizYanit, match="429"):
        _saglayici(isleyici, bekle=beklemeler.append).tamamla(_istek())

    assert 3 <= len(gelen) <= 8
    assert sum(beklemeler) <= 75


@pytest.mark.parametrize(
    "yanit",
    [
        httpx.Response(429, text="quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier"),
        httpx.Response(429, headers={"Retry-After": "3600"}),
        httpx.Response(500),
    ],
)
def test_beklemenin_ise_yaramayacagi_durumda_hemen_vazgecer(yanit):
    isleyici, gelen = _sirayla(yanit)
    beklemeler = []

    with pytest.raises(LlmGecersizYanit):
        _saglayici(isleyici, bekle=beklemeler.append).tamamla(_istek())

    assert (len(gelen), beklemeler) == (1, [])



@pytest.mark.parametrize("kaydeden", [False, True])
def test_her_yeniden_gonderim_giden_veriye_ayri_yazilir(tmp_path, kaydeden):
    """Panel dışarı gideni aynen gösterir (FR-61): 429 sonrası gövde yeniden gitmiştir."""
    isleyici, gelen = _sirayla(httpx.Response(429), httpx.Response(429), _tamam(), _tamam())
    saglayici = _saglayici(isleyici)
    if kaydeden:
        saglayici = KayitSaglayici(tmp_path / "kayit.json", ic=saglayici)
    kayitli = KayitliSaglayici(saglayici)

    kayitli.tamamla(_istek(kullanici="ilk"))
    ilk = kayitli.kayitlari_al()
    kayitli.tamamla(_istek(kullanici="ikinci"))
    ikinci = kayitli.kayitlari_al()

    assert len(gelen) == 4
    assert [k.giden_metin for k in ilk] == ["ilk"] * 3
    assert [k.giden_metin for k in ikinci] == ["ikinci"]
