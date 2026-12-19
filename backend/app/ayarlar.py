"""Ortam değişkenlerinden okunan ayarlar.

Değerler koda gömülmez; ``.env.example`` dosyasındaki adlarla ortamdan gelir.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

VARSAYILAN_VERI_KLASORU = "./veri"
VERITABANI_DOSYASI = "bep.sqlite3"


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
    )
