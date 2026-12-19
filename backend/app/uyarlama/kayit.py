"""Dışarı giden her LLM çağrısını kaydeden sağlayıcı sarmalayıcısı (FR-61, docs/11 bölüm 13).

Kayıt öğrenci kimliği taşımaz: yalnızca amaç, giden metin, bayt sayısı, model ve süre.
Kayıtlar bellekte toplanır; veritabanına yazmak çağıranın işidir (iş parçacığı güvenli).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from app.llm import LlmIstegi, LlmSaglayici, LlmUlasilamadi


@dataclass(frozen=True)
class CagriKaydi:
    amac: str
    giden_metin: str
    giden_bayt: int
    model: str
    sure_ms: int


def giden_metin(istek: LlmIstegi) -> str:
    """Panelde gösterilen metin: görevin JSON gövdesi ve varsa düzeltme notu.
    Sabit kural metni (`sistem`) öğrenciye veya soruya ait bilgi taşımadığı için gösterilmez."""
    return istek.kullanici if not istek.duzeltme else f"{istek.kullanici}\n{istek.duzeltme}"


class KayitliSaglayici:
    def __init__(self, ic: LlmSaglayici) -> None:
        self.ic = ic
        self.ad = ic.ad
        self.model = ic.model
        self._kayitlar: list[CagriKaydi] = []
        self._kilit = threading.Lock()

    def tamamla(self, istek: LlmIstegi) -> str:
        if getattr(self.ic, "oynatim", False):
            return self.ic.tamamla(istek)  # kayıttan oynatma: veri dışarı gitmedi, kayıt yok
        baslangic = time.perf_counter()
        try:
            yanit = self.ic.tamamla(istek)
        except LlmUlasilamadi:
            raise  # API'ye ulaşılamadı: veri gitmedi, kayıt yok
        except Exception:
            self._kaydet(istek, baslangic)  # zaman aşımı veya bozuk yanıt: veri gitti
            raise
        self._kaydet(istek, baslangic)
        return yanit

    def _kaydet(self, istek: LlmIstegi, baslangic: float) -> None:
        metin = giden_metin(istek)
        kayit = CagriKaydi(
            amac=istek.amac,
            giden_metin=metin,
            giden_bayt=len(metin.encode("utf-8")),
            model=self.model,
            sure_ms=round((time.perf_counter() - baslangic) * 1000),
        )
        # Hız sınırında yeniden gönderilen gövde her gidişiyle ayrı satırdır (FR-61).
        adet = getattr(self.ic, "son_gonderim_sayisi", 1)
        with self._kilit:
            self._kayitlar.extend([kayit] * adet)

    def kayitlari_al(self) -> list[CagriKaydi]:
        """Toplanan kayıtları verir ve listeyi boşaltır."""
        with self._kilit:
            kayitlar, self._kayitlar = self._kayitlar, []
        return kayitlar
