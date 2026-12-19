"""OpenAI uyumlu `/chat/completions` ucuna bağlanan sağlayıcı.

Çoğu sağlayıcı bu biçimi sunduğu için sağlayıcı değiştirmek yalnızca ayardır (NFR-06).
Anahtar yalnızca yetki başlığında gider; hata mesajına, repr'e ve loga yazılmaz.
"""

from __future__ import annotations

import httpx

from .saglayici import LlmGecersizYanit, LlmIstegi, LlmUlasilamadi, LlmZamanAsimi

VARSAYILAN_ZAMAN_ASIMI = 30.0  # saniye; aşılırsa bir başarısız deneme sayılır


class OpenAiUyumluSaglayici:
    def __init__(
        self,
        ad: str,
        taban_adres: str,
        model: str,
        anahtar: str = "",
        *,
        zaman_asimi: float = VARSAYILAN_ZAMAN_ASIMI,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.ad = ad
        self.model = model
        self._adres = taban_adres.rstrip("/") + "/chat/completions"
        self._anahtar = anahtar
        self._istemci = httpx.Client(timeout=zaman_asimi, transport=transport)

    def __repr__(self) -> str:
        return f"OpenAiUyumluSaglayici(ad={self.ad!r}, model={self.model!r})"

    def kapat(self) -> None:
        self._istemci.close()

    def tamamla(self, istek: LlmIstegi) -> str:
        mesajlar = [
            {"role": "system", "content": istek.sistem},
            {"role": "user", "content": istek.kullanici},
        ]
        if istek.duzeltme:
            mesajlar.append({"role": "user", "content": istek.duzeltme})
        govde = {
            "model": self.model,
            "messages": mesajlar,
            "temperature": istek.sicaklik,
            "response_format": {"type": "json_object"},
        }
        basliklar = {"Authorization": f"Bearer {self._anahtar}"} if self._anahtar else {}

        try:
            yanit = self._istemci.post(self._adres, json=govde, headers=basliklar)
        except httpx.TimeoutException:
            raise LlmZamanAsimi("LLM API zamanında yanıt vermedi.") from None
        except httpx.TransportError:
            raise LlmUlasilamadi("LLM API'ye ulaşılamadı.") from None

        durum = yanit.status_code
        if durum == 429 or durum >= 500:
            raise LlmGecersizYanit(f"LLM API {durum} döndü.")
        if durum in (401, 403):
            raise LlmUlasilamadi(f"LLM API anahtarı kabul etmedi ({durum}).")
        if durum >= 400:
            raise LlmUlasilamadi(f"LLM API isteği kabul etmedi ({durum}); adresi, modeli ve anahtarı denetleyin.")

        try:
            icerik = yanit.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise LlmGecersizYanit("LLM API yanıtı beklenen biçimde değil.") from None
        if not isinstance(icerik, str) or not icerik.strip():
            raise LlmGecersizYanit("LLM API boş yanıt döndü.")
        return icerik
