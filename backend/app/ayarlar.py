"""Ortam değişkenlerinden okunan ayarlar.

Değerler koda gömülmez; ``.env.example`` dosyasındaki adlarla ortamdan gelir.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

VARSAYILAN_VERI_KLASORU = "./veri"
VERITABANI_DOSYASI = "bep.sqlite3"
# Özgün dosya sunucuda en çok 24 saat durur (AGENTS.md kural 5, V7).
EN_COK_OZGUN_SAAT = 24


def _ozgun_saati_coz(ham: str | None) -> int:
    """Boşsa 24; tam sayı değilse veya 1..24 dışındaysa hata verir."""
    if ham is None or not ham.strip():
        return EN_COK_OZGUN_SAAT
    try:
        return int(ham.strip())
    except ValueError:
        raise ValueError("OZGUN_SAAT 1 ile 24 arasında bir tam sayı olmalıdır.") from None


@dataclass
class Ayarlar:
    LLM_SAGLAYICI: str = ""
    LLM_TABAN_ADRES: str = ""
    LLM_MODEL: str = ""
    # Gizli değerler repr'de görünmez; yanlışlıkla loglanmasın.
    LLM_ANAHTAR: str = field(default="", repr=False)
    BEP_SIFRE_ANAHTARI: str = field(default="", repr=False)
    VERI_KLASORU: str = VARSAYILAN_VERI_KLASORU
    BACKEND_ADRES: str = ""
    OZGUN_SAAT: int = EN_COK_OZGUN_SAAT

    def __post_init__(self) -> None:
        # 24 saati aşan değer sessizce kırpılmaz; yanlış ayar açılışta görünür.
        if (
            isinstance(self.OZGUN_SAAT, bool)
            or not isinstance(self.OZGUN_SAAT, int)
            or not 1 <= self.OZGUN_SAAT <= EN_COK_OZGUN_SAAT
        ):
            raise ValueError("OZGUN_SAAT 1 ile 24 arasında bir tam sayı olmalıdır.")

    @property
    def ozgun_suresi(self) -> timedelta:
        return timedelta(hours=self.OZGUN_SAAT)

    @property
    def veri_klasoru(self) -> Path:
        return Path(self.VERI_KLASORU or VARSAYILAN_VERI_KLASORU)

    @property
    def veritabani_yolu(self) -> Path:
        return self.veri_klasoru / VERITABANI_DOSYASI

    @property
    def veritabani_url(self) -> str:
        return f"sqlite:///{self.veritabani_yolu}"


def ayarlari_oku() -> Ayarlar:
    """Ortamı her çağrıda yeniden okur (önbellek yok)."""
    return Ayarlar(
        LLM_SAGLAYICI=os.environ.get("LLM_SAGLAYICI", ""),
        LLM_TABAN_ADRES=os.environ.get("LLM_TABAN_ADRES", ""),
        LLM_MODEL=os.environ.get("LLM_MODEL", ""),
        LLM_ANAHTAR=os.environ.get("LLM_ANAHTAR", ""),
        BEP_SIFRE_ANAHTARI=os.environ.get("BEP_SIFRE_ANAHTARI", ""),
        VERI_KLASORU=os.environ.get("VERI_KLASORU") or VARSAYILAN_VERI_KLASORU,
        BACKEND_ADRES=os.environ.get("BACKEND_ADRES", ""),
        OZGUN_SAAT=_ozgun_saati_coz(os.environ.get("OZGUN_SAAT")),
    )
