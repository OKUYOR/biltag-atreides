"""OpenAI uyumlu `/chat/completions` ucuna bağlanan sağlayıcı.

Çoğu sağlayıcı bu biçimi sunduğu için sağlayıcı değiştirmek yalnızca ayardır (NFR-06).
Anahtar yalnızca yetki başlığında gider; hata mesajına, repr'e ve loga yazılmaz.
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable

import httpx

from .saglayici import LlmGecersizYanit, LlmIstegi, LlmUlasilamadi, LlmZamanAsimi

VARSAYILAN_ZAMAN_ASIMI = 30.0  # saniye; aşılırsa bir başarısız deneme sayılır

# Hız sınırı (429) ve yoğunluk (503) geçicidir: bekleyip yeniden denenir. Ücretsiz katmanlar
# dakikalık sınır koyar, bu yüzden toplam bekleme bir dakikayı biraz aşabilir.
GECICI_DURUMLAR = (429, 503)
BEKLEME_ADIMLARI = (2.0, 4.0, 8.0, 15.0, 30.0)  # sağlayıcı daha uzun süre söylemezse
EN_COK_BEKLEME = 75.0
_GOVDEDEKI_SURE = re.compile(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"')


def _onerilen_bekleme(yanit: httpx.Response) -> float:
    """`Retry-After` başlığı ya da gövdedeki `retryDelay` (Gemini); yoksa 0."""
    try:
        return float(yanit.headers.get("retry-after", ""))
    except ValueError:
        eslesme = _GOVDEDEKI_SURE.search(yanit.text)
        return float(eslesme.group(1)) if eslesme else 0.0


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
        bekle: Callable[[float], None] = time.sleep,
    ) -> None:
        self.ad = ad
        self.model = model
        self._adres = taban_adres.rstrip("/") + "/chat/completions"
        self._anahtar = anahtar
        self._istemci = httpx.Client(timeout=zaman_asimi, transport=transport)
        self._bekle = bekle
        self._kilit = threading.Lock()
        self._yerel = threading.local()
        self.beklenen_sure = 0.0  # hız sınırı yüzünden beklenen toplam saniye (ölçüm için)

    def __repr__(self) -> str:
        return f"OpenAiUyumluSaglayici(ad={self.ad!r}, model={self.model!r})"

    @property
    def son_gonderim_sayisi(self) -> int:
        """Bu iş parçacığındaki son çağrıda gövdenin kaç kez gönderildiği."""
        return getattr(self._yerel, "gonderim", 1)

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

        yanit = self._gonder(govde, basliklar)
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

    def _gonder(self, govde: dict, basliklar: dict) -> httpx.Response:
        """İsteği gönderir; geçici hatada `EN_COK_BEKLEME` saniyeyi aşmadan yeniden dener."""
        toplam, deneme = 0.0, 0
        while True:
            self._yerel.gonderim = deneme + 1
            try:
                yanit = self._istemci.post(self._adres, json=govde, headers=basliklar)
            except httpx.TimeoutException:
                raise LlmZamanAsimi("LLM API zamanında yanıt vermedi.") from None
            except httpx.TransportError:
                raise LlmUlasilamadi("LLM API'ye ulaşılamadı.") from None
            # Günlük kota dolduysa beklemek işe yaramaz.
            if yanit.status_code not in GECICI_DURUMLAR or "PerDay" in yanit.text:
                return yanit
            adim = BEKLEME_ADIMLARI[min(deneme, len(BEKLEME_ADIMLARI) - 1)]
            sure = max(adim, _onerilen_bekleme(yanit))
            if toplam + sure > EN_COK_BEKLEME:
                return yanit
            self._bekle(sure)
            toplam, deneme = toplam + sure, deneme + 1
            with self._kilit:
                self.beklenen_sure += sure
