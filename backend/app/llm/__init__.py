"""LLM arayüzü. Sağlayıcı ortam değişkenlerinden seçilir (docs/03-teknik-mimari.md)."""

from __future__ import annotations

from app.ayarlar import Ayarlar, ayarlari_oku

from .kayit import KAYIT_SAGLAYICI_ADI, VARSAYILAN_KAYIT_ADI, KayitSaglayici, kayit_hedefi
from .openai_uyumlu import OpenAiUyumluSaglayici
from .saglayici import (
    LlmAmaci,
    LlmGecersizYanit,
    LlmHatasi,
    LlmIstegi,
    LlmSaglayici,
    LlmUlasilamadi,
    LlmZamanAsimi,
    SahteSaglayici,
)


def saglayici_olustur(ayarlar: Ayarlar | None = None) -> LlmSaglayici:
    """`LLM_SAGLAYICI` sağlayıcının adıdır (çıktıdaki `uretim.saglayici`). Adres, model ve
    anahtar `LLM_TABAN_ADRES`, `LLM_MODEL`, `LLM_ANAHTAR` değişkenlerinden gelir ve OpenAI
    uyumlu uca bağlanılır. Ayar verilmezse ortam okunur.

    `LLM_SAGLAYICI=kayit` ise hiçbir yere bağlanılmaz; yanıtlar `LLM_KAYIT_DOSYASI`
    (boşsa veri klasöründeki `llm_kayit.json`) dosyasından oynatılır. Gerçek sağlayıcıda
    `LLM_KAYIT_DOSYASI` verilmişse yanıtlar oraya kaydedilir."""
    ayarlar = ayarlar if ayarlar is not None else ayarlari_oku()
    ad = ayarlar.LLM_SAGLAYICI.strip()
    if ad == KAYIT_SAGLAYICI_ADI:
        return KayitSaglayici(kayit_hedefi() or ayarlar.veri_klasoru / VARSAYILAN_KAYIT_ADI)
    taban_adres = ayarlar.LLM_TABAN_ADRES.strip()
    model = ayarlar.LLM_MODEL.strip()
    eksik = [
        degisken
        for degisken, deger in (
            ("LLM_SAGLAYICI", ad),
            ("LLM_TABAN_ADRES", taban_adres),
            ("LLM_MODEL", model),
        )
        if not deger
    ]
    if eksik:
        raise LlmUlasilamadi(f"LLM ayarı eksik: {', '.join(eksik)}.")
    saglayici = OpenAiUyumluSaglayici(ad, taban_adres, model, ayarlar.LLM_ANAHTAR.strip())
    hedef = kayit_hedefi()
    return KayitSaglayici(hedef, ic=saglayici) if hedef else saglayici


__all__ = [
    "KayitSaglayici",
    "LlmAmaci",
    "LlmGecersizYanit",
    "LlmHatasi",
    "LlmIstegi",
    "LlmSaglayici",
    "LlmUlasilamadi",
    "LlmZamanAsimi",
    "OpenAiUyumluSaglayici",
    "SahteSaglayici",
    "saglayici_olustur",
]
