"""LLM'e giden tek kapı: istek nesnesi, sağlayıcı arayüzü, hatalar ve testler için sahte sağlayıcı.

LLM yalnızca `LlmSaglayici.tamamla` üzerinden çağrılır (docs/08-kodlama-standartlari.md).
Sağlayıcı ham metni döndürür; JSON'u okuyup Pydantic ile doğrulamak çağıranın işidir.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal, Protocol

LlmAmaci = Literal["uyarlama", "islem_cikarma", "uyari"]


class LlmHatasi(Exception):
    """LLM çağrısındaki bütün hataların tabanı. Mesajda anahtar veya öğrenci bilgisi bulunmaz."""


class LlmZamanAsimi(LlmHatasi):
    """Yanıt süresinde gelmedi. Bir başarısız deneme sayılır."""


class LlmGecersizYanit(LlmHatasi):
    """Yanıt geldi ama kullanılamaz (bozuk JSON, şemaya uymuyor, hız sınırı, sunucu hatası).
    Bir başarısız deneme sayılır."""


class LlmUlasilamadi(LlmHatasi):
    """API'ye ulaşılamıyor veya ayar yanlış. Deneme sayılmaz, çağırana çıkar (502 LLM_ULASILAMADI)."""


@dataclass(frozen=True)
class LlmIstegi:
    """Modele giden her şey. Öğrenciye ait alan yoktur.

    `kullanici` görevin JSON gövdesidir (docs/11-ornek-json.md bölüm 1).
    `duzeltme` yalnızca yeniden üretimde dolar ve önceki denemenin gerekçesini taşır.
    """

    amac: LlmAmaci
    sistem: str
    kullanici: str
    duzeltme: str | None = None
    sicaklik: float = 0.0


class LlmSaglayici(Protocol):
    ad: str
    model: str

    def tamamla(self, istek: LlmIstegi) -> str:
        """Modelin yanıt metnini döndürür; hata olursa `LlmHatasi` alt sınıfını fırlatır."""
        ...


Yanit = str | BaseException


class SahteSaglayici:
    """Testler için: yanıtları sırayla veya bir fonksiyonla verir, gelen istekleri saklar.

    Listedeki ya da fonksiyonun döndürdüğü bir hata nesnesi fırlatılır.
    """

    def __init__(
        self,
        yanitlar: Iterable[Yanit] | None = None,
        *,
        yanitla: Callable[[LlmIstegi], Yanit] | None = None,
        ad: str = "sahte",
        model: str = "sahte",
    ) -> None:
        if (yanitlar is None) == (yanitla is None):
            raise ValueError("Sahte sağlayıcıya ya yanıt listesi ya da yanıt fonksiyonu verilir.")
        self.ad = ad
        self.model = model
        self.istekler: list[LlmIstegi] = []
        self._yanitlar = list(yanitlar) if yanitlar is not None else []
        self._yanitla = yanitla
        self._kilit = threading.Lock()

    def tamamla(self, istek: LlmIstegi) -> str:
        with self._kilit:
            self.istekler.append(istek)
            if self._yanitla is not None:
                yanit = self._yanitla(istek)
            elif self._yanitlar:
                yanit = self._yanitlar.pop(0)
            else:
                raise AssertionError("Sahte sağlayıcının sırada yanıtı kalmadı.")
        if isinstance(yanit, BaseException):
            raise yanit
        return yanit
