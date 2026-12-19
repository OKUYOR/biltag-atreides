"""olc.py'yi denemek icin SENTETIK kagit klasoru uretir (gercek kagit yerine gecmez).

    python deneme/ocr/ornek_uret.py /tmp/ornek-kagitlar
    python deneme/ocr/olc.py /tmp/ornek-kagitlar

Sorular uydurmadir; yazi tipi sistemden alinir (DejaVu/Liberation/Noto). Uretilen dosyalari
repoya koymayin; gercek deneme icin ``deneme/ocr/fotograflar/`` kullanin (git'e girmez).
"""

from __future__ import annotations

import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "backend"))
sys.path.insert(0, str(KOK / "backend" / "tests"))

from girdi.ornek_kagit import (  # noqa: E402
    CEVIZ_SORUSU,
    ceviz_goruntusu,
    ceviz_pdf,
    fotograf_uret,
    golgeli_tarama,
    iki_sutunlu_sayfa,
    jpg_bayt,
    metinli_pdf,
    metinsiz_pdf,
    pdf_goruntuleri,
    png_bayt,
    yan_resimli_sayfa,
)

IKI_SUTUN = [
    "1. Bir sınıfta 12 kız ve 15 erkek öğrenci vardır. Sınıfta toplam kaç öğrenci vardır?",
    "2. Ayşe 36 sayfalık kitabının 14 sayfasını okudu. Geriye okuyacağı sayfa sayısı kaçtır?",
    "3. Bir kutuda 8 kalem vardır. Kutuya 5 kalem daha konursa kaç kalem olur?",
    "4. Elif'in 20 lirası vardı. 7 lira harcadı. Kaç lirası kaldı?",
]
YAN_RESIM = [
    "1. Yandaki şekilde kaç tane üçgen vardır?",
    CEVIZ_SORUSU.replace("1.", "2.", 1),
]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    klasor = Path(sys.argv[1])
    klasor.mkdir(parents=True, exist_ok=True)

    def yaz(ad: str, veri: bytes, beklenen: list[str]) -> None:
        (klasor / ad).write_bytes(veri)
        (klasor / f"{ad}.beklenen.txt").write_text("\n".join(beklenen) + "\n", encoding="utf-8")

    ceviz = ceviz_goruntusu()
    yaz("ceviz.pdf", ceviz_pdf(), [CEVIZ_SORUSU])
    yaz("ceviz.png", png_bayt(ceviz), [CEVIZ_SORUSU])
    yaz("ceviz-egik-golgeli.jpg", jpg_bayt(fotograf_uret(ceviz, golge=0.45)[0]), [CEVIZ_SORUSU])
    yaz("ceviz-golgeli-tarama.png", png_bayt(golgeli_tarama(ceviz, golge=0.5)), [CEVIZ_SORUSU])
    yaz("ceviz-taranmis.pdf", metinsiz_pdf([ceviz]), [CEVIZ_SORUSU])
    iki = metinli_pdf([iki_sutunlu_sayfa()])
    yaz("iki-sutun.pdf", iki, IKI_SUTUN)
    yaz("iki-sutun.png", png_bayt(pdf_goruntuleri(iki)[0]), IKI_SUTUN)
    yan = metinli_pdf([yan_resimli_sayfa()])
    yaz("yan-resim.png", png_bayt(pdf_goruntuleri(yan)[0]), YAN_RESIM)
    print(f"{klasor} icine 8 sentetik kagit yazildi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
