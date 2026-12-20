"""Ek demo kâğıtlarını (docs/demo/kagit-*.pdf) HTML'den Chrome ile üretir.

    python docs/demo/kaynak/uret.py

Okul adları ve sorular uydurmadır (AGENTS.md kural 7). Chrome veya Chromium gerekir.
"""

from __future__ import annotations

import html
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEMO = Path(__file__).resolve().parents[1]

OTOBUS = """<svg viewBox="0 0 120 70" width="150"><rect x="5" y="10" width="105" height="42" rx="8"
fill="none" stroke="#000" stroke-width="2.5"/><rect x="14" y="18" width="18" height="14" fill="none"
stroke="#000" stroke-width="2"/><rect x="38" y="18" width="18" height="14" fill="none" stroke="#000"
stroke-width="2"/><rect x="62" y="18" width="18" height="14" fill="none" stroke="#000" stroke-width="2"/>
<rect x="86" y="18" width="16" height="26" fill="none" stroke="#000" stroke-width="2"/>
<circle cx="28" cy="55" r="8" fill="#fff" stroke="#000" stroke-width="2.5"/><circle cx="88" cy="55" r="8"
fill="#fff" stroke="#000" stroke-width="2.5"/></svg>"""

SIMIT = """<svg viewBox="0 0 120 70" width="150"><rect x="4" y="44" width="112" height="10" rx="3"
fill="none" stroke="#000" stroke-width="2.5"/><circle cx="25" cy="30" r="13" fill="none" stroke="#000"
stroke-width="5"/><circle cx="60" cy="30" r="13" fill="none" stroke="#000" stroke-width="5"/>
<circle cx="95" cy="30" r="13" fill="none" stroke="#000" stroke-width="5"/></svg>"""

KITAP = """<svg viewBox="0 0 120 70" width="150"><path d="M60 14 C45 6 22 6 8 12 V60 C22 54 45 54 60 62 Z"
fill="none" stroke="#000" stroke-width="2.5"/><path d="M60 14 C75 6 98 6 112 12 V60 C98 54 75 54 60 62 Z"
fill="none" stroke="#000" stroke-width="2.5"/><path d="M18 24 H48 M18 34 H48 M18 44 H48 M72 24 H102
M72 34 H102 M72 44 H102" stroke="#000" stroke-width="1.5"/></svg>"""

KAGITLAR = [
    {
        "ad": "kagit-toplama-cikarma",
        "okul": "Çınarlı İlkokulu",
        "baslik": "3. Sınıf Matematik: Toplama ve Çıkarma Problemleri",
        "resim": OTOBUS,
        "sorular": [
            "Bir otobüste 42 yolcu vardı. İlk durakta 13 yolcu indiğine göre otobüste kaç yolcu kalmıştır?",
            "Zeynep'in kumbarasında 125 lira vardı. Annesi kumbaraya 48 lira daha attığına göre "
            "kumbarada kaç lira olmuştur?",
            "Bir manavda 64 kilogram elma vardı. Gün içinde 27 kilogramı satıldığına göre manavda kaç "
            "kilogram elma kalmıştır?",
            "Bir kütüphanede 230 kitap vardı. Kütüphaneye 45 yeni kitap bağışlandığına göre "
            "kütüphanede kaç kitap olmuştur?",
        ],
    },
    {
        "ad": "kagit-carpma-bolme",
        "okul": "Yıldız İlkokulu",
        "baslik": "3. Sınıf Matematik: Çarpma ve Bölme Problemleri",
        "resim": SIMIT,
        "sorular": [
            "Bir fırıncı 96 simidi 8 tepsiye eşit olarak dizmiştir. Her tepside kaç simit vardır?",
            "Bir tiyatro salonunda 18 sıra ve her sırada 14 koltuk vardır. Salonda kaç koltuk vardır?",
            "Bir kutuda 24 kalem vardır. Öğretmen 6 kutu kalem aldığına göre toplam kaç kalem almıştır?",
            "Bir bahçede 7 sıra ağaç vardır. Her sırada 9 ağaç olduğuna göre bahçede kaç ağaç vardır?",
        ],
    },
    {
        "ad": "kagit-karisik",
        "okul": "Papatya İlkokulu",
        "baslik": "3. Sınıf Matematik: Karışık Problemler",
        "resim": KITAP,
        "sorular": [
            "Can'ın 50 bilyesi vardı. Ahmet'e 12, Mert'e 9 bilye verdiğine göre Can'ın kaç bilyesi "
            "kalmıştır?",
            "Bir kitap 240 sayfadır. Deniz kitabın 95 sayfasını okuduğuna göre okuması gereken kaç "
            "sayfa kalmıştır?",
            "Bir kırtasiyeci her birinde 12 kalem olan 15 paket kalem aldı. Bu kalemlerin 60 tanesini "
            "sattığına göre kırtasiyecide kaç kalem kalmıştır?",
            "Bir çiçekçide 18 gül ve 27 papatya vardır. Çiçekçide toplam kaç çiçek vardır?",
        ],
    },
]

STIL = """
@page { size: A4; margin: 18mm 20mm; }
body { font-family: Arial, "Liberation Sans", sans-serif; font-size: 13pt; color: #000; }
.okul { text-align: center; font-weight: bold; font-size: 17pt; margin: 0; }
.alt { text-align: center; font-size: 12pt; margin: 4mm 0 8mm; }
.ust { display: flex; justify-content: space-between; font-size: 10pt;
       border-bottom: 1.5px solid #000; padding-bottom: 2mm; margin-bottom: 10mm; }
.soru { display: flex; justify-content: space-between; align-items: flex-start; min-height: 46mm; }
.soru p { width: 64%; line-height: 1.5; margin: 0; }
.son { position: fixed; bottom: 0; font-size: 10pt; }
"""


def sayfa(k: dict) -> str:
    sorular = []
    for i, metin in enumerate(k["sorular"], 1):
        resim = k["resim"] if i == 1 else ""
        sorular.append(f'<div class="soru"><p>{i}. {html.escape(metin)}</p>{resim}</div>')
    return (
        f'<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>{k["ad"]}</title>'
        f"<style>{STIL}</style></head><body>"
        f'<p class="okul">{k["okul"]}</p><p class="alt">{html.escape(k["baslik"])}</p>'
        '<div class="ust"><span>Adı Soyadı: ..........................................</span>'
        "<span>Tarih: .... / .... / ........</span></div>"
        + "".join(sorular)
        + '<p class="son">Başarılar dileriz.</p></body></html>'
    )


def chrome() -> str:
    for ad in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        if yol := shutil.which(ad):
            return yol
    sys.exit("Chrome veya Chromium bulunamadı.")


def main() -> int:
    tarayici = chrome()
    with tempfile.TemporaryDirectory() as gecici:
        for k in KAGITLAR:
            kaynak = Path(gecici) / f"{k['ad']}.html"
            kaynak.write_text(sayfa(k), encoding="utf-8")
            hedef = DEMO / f"{k['ad']}.pdf"
            subprocess.run(
                [tarayici, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                 f"--print-to-pdf={hedef}", kaynak.as_uri()],
                check=True, capture_output=True,
            )
            print(hedef.relative_to(DEMO.parents[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
