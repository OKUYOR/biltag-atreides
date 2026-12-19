"""Gerçek yanıtları dosyaya kaydeden ve internetsizken oradan okuyan sağlayıcı (issue #10, R1).

- Kayıt: `LLM_KAYIT_DOSYASI` verilmişken gerçek sağlayıcının başarılı yanıtları o dosyaya yazılır.
- Oynatma: `LLM_SAGLAYICI=kayit` iken yanıtlar dosyadan okunur, hiçbir şey dışarı gitmez.
  Çıktıda sağlayıcı "kayit" görünür; kayıttan oynatma canlı gibi gösterilmez.

İstek birebir aynıysa (amaç, kural metni, soru, düzeltme notu) yanıt bulunur; promptlar
değişince yeniden kayıt gerekir. Dosyada soru metinleri ve model yanıtları durur, anahtar
veya öğrenci bilgisi yoktur.

Dışarı giden çağrıları veritabanına yazan `uyarlama.kayit.KayitliSaglayici` ayrı bir şeydir.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path

from .saglayici import LlmIstegi, LlmSaglayici, LlmUlasilamadi

KAYIT_SAGLAYICI_ADI = "kayit"
VARSAYILAN_KAYIT_ADI = "llm_kayit.json"
SURUM = 1

# Her istek kendi sağlayıcısını kurar; aynı dosyaya yazanlar bu kilitte sıraya girer.
_dosya_kilidi = threading.Lock()


def kayit_hedefi() -> Path | None:
    """`LLM_KAYIT_DOSYASI`; verilmemişse gerçek yanıtlar kaydedilmez."""
    yol = os.environ.get("LLM_KAYIT_DOSYASI", "").strip()
    return Path(yol) if yol else None


def _anahtar(istek: LlmIstegi) -> str:
    govde = json.dumps([istek.amac, istek.sistem, istek.kullanici, istek.duzeltme], ensure_ascii=False)
    return hashlib.sha256(govde.encode("utf-8")).hexdigest()


def _oku(dosya: Path) -> dict:
    """Kayıt dosyası; yoksa `FileNotFoundError`, bozuksa `ValueError`."""
    veri = json.loads(dosya.read_text(encoding="utf-8"))
    if not (
        isinstance(veri, dict)
        and veri.get("surum") == SURUM
        and isinstance(veri.get("model"), str)
        and isinstance(veri.get("yanitlar"), dict)
    ):
        raise ValueError("Kayıt dosyası beklenen biçimde değil.")
    return veri


class KayitSaglayici:
    """`ic` verilirse onun yanıtlarını kaydeder, verilmezse dosyadan oynatır.

    Aynı istek bir kayıtta birden çok kez giderse (aynı ayarlı iki öğrenci) yanıtların hepsi
    saklanır ve sırayla oynatılır. İsteği sonradan yeniden kaydeden sağlayıcı eskisini siler.
    """

    def __init__(self, dosya: Path, ic: LlmSaglayici | None = None) -> None:
        self.dosya = Path(dosya)
        self.ic = ic
        self.oynatim = ic is None
        self._kilit = threading.Lock()
        self._yazilan: set[str] = set()
        self._sira: dict[str, int] = {}
        if ic is not None:
            self.ad, self.model = ic.ad, ic.model
            return
        try:
            veri = _oku(self.dosya)
        except FileNotFoundError:
            raise LlmUlasilamadi(f"Kayıt dosyası yok: {self.dosya}") from None
        except (OSError, ValueError):
            raise LlmUlasilamadi(f"Kayıt dosyası okunamadı veya bozuk: {self.dosya}") from None
        self.ad, self.model = KAYIT_SAGLAYICI_ADI, veri["model"]
        self._yanitlar: dict = veri["yanitlar"]

    def __repr__(self) -> str:
        return f"KayitSaglayici(dosya={str(self.dosya)!r}, oynatim={self.oynatim})"

    def tamamla(self, istek: LlmIstegi) -> str:
        anahtar = _anahtar(istek)
        if self.ic is None:
            return self._oynat(anahtar, istek.amac)
        yanit = self.ic.tamamla(istek)  # hata olursa kaydedilmez
        self._kaydet(anahtar, istek, yanit)
        return yanit

    @property
    def son_gonderim_sayisi(self) -> int:
        return getattr(self.ic, "son_gonderim_sayisi", 1)

    def kapat(self) -> None:
        kapat = getattr(self.ic, "kapat", None)
        if callable(kapat):
            kapat()

    def _oynat(self, anahtar: str, amac: str) -> str:
        kayit = self._yanitlar.get(anahtar)
        if not kayit:
            raise LlmUlasilamadi(f"Kayıtta bu isteğin yanıtı yok ({amac}).")
        with self._kilit:
            sira = self._sira.get(anahtar, 0)
            self._sira[anahtar] = sira + 1
        return kayit["yanitlar"][sira % len(kayit["yanitlar"])]

    def _kaydet(self, anahtar: str, istek: LlmIstegi, yanit: str) -> None:
        with _dosya_kilidi:
            try:
                veri = _oku(self.dosya)
            except (FileNotFoundError, ValueError):
                veri = None
            # Dosya tek sağlayıcı ve modelin kaydıdır; model değişince baştan başlar.
            if veri is None or (veri.get("saglayici"), veri["model"]) != (self.ad, self.model):
                veri = {"surum": SURUM, "saglayici": self.ad, "model": self.model, "yanitlar": {}}
            if anahtar not in self._yazilan or anahtar not in veri["yanitlar"]:
                veri["yanitlar"][anahtar] = {
                    "amac": istek.amac,
                    "kullanici": istek.kullanici,
                    "duzeltme": istek.duzeltme,
                    "yanitlar": [],
                }
            veri["yanitlar"][anahtar]["yanitlar"].append(yanit)
            self._yazilan.add(anahtar)

            self.dosya.parent.mkdir(parents=True, exist_ok=True)
            gecici = self.dosya.with_name(self.dosya.name + ".yeni")
            gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(gecici, self.dosya)
