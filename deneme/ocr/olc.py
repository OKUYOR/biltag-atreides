"""OCR ve parca olcumu: bir klasordeki kagitlari okur, tablo basar, onizleme cizer.

Kullanim (depo kokunden):

    python deneme/ocr/olc.py deneme/ocr/fotograflar
    python deneme/ocr/olc.py KLASOR --cikti KLASOR/onizleme

Her kagit (.jpg, .jpeg, .png, .pdf) sunucudaki hatla ayni sekilde okunur
(``app.girdi.okuyucu``). Dosya hicbir yere gonderilmez.

Kagidin yanina ``<dosya adi>.beklenen.txt`` konursa hatalar olculur. Bu dosyada her satir
bir sorudur ve numarasiyla yazilir: ``1. 48 cevizi olan Ali, ...``.

Tablo sutunlari:
- soru: bulunan soru sayisi (beklenen varsa "bulunan/beklenen")
- sayi_hatasi: beklenen ve okunan metindeki sayilarin farki (eksik + fazla sayi)
- tr_harf_hatasi: hizalanan metinde yanlis/eksik/fazla s g i I c o u (kucuk/buyuk) harf sayisi
- elle: elle kontrole dusen soru sayisi
- sure_sn: kagit basina sure (model yukleme haric; o ayrica yazilir)

Onizleme: her sayfa icin ``<ad>-s<no>.png``; soru parcalari yesil (numarasiyla), koru mavi,
sabit turuncu, atilan ayirma cizgileri kirmizi.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "backend"))

from app.girdi import ocr, okuyucu  # noqa: E402
from app.girdi.tipler import OkumaSonucu, SayfaSonucu  # noqa: E402
from app.semalar import ApiHatasi  # noqa: E402

UZANTILAR = {".jpg", ".jpeg", ".png", ".pdf"}
TURKCE_HARFLER = set("şğıİçöüŞĞÇÖÜI")
_SAYI = re.compile(r"\d+(?:[.,]\d+)?")

RENKLER = {  # BGR
    "soru": (40, 160, 40),
    "koru": (200, 110, 20),
    "sabit": (0, 140, 255),
    "atilan": (0, 0, 220),
}


# --- Olcumler --------------------------------------------------------------------------------


def sayi_hatasi(beklenen: str, okunan: str) -> int:
    """Eksik ve fazla sayilarin toplami (sira onemsiz)."""
    b = Counter(_SAYI.findall(beklenen))
    o = Counter(_SAYI.findall(okunan))
    return sum(((b - o) + (o - b)).values())


def turkce_harf_hatasi(beklenen: str, okunan: str) -> int:
    """Karakter hizalamasinda esit olmayan bolgelerdeki Turkce harf sayisi."""
    hata = 0
    for islem, b0, b1, o0, o1 in difflib.SequenceMatcher(None, beklenen, okunan, autojunk=False).get_opcodes():
        if islem == "equal":
            continue
        hata += sum(1 for h in beklenen[b0:b1] if h in TURKCE_HARFLER)
        hata += sum(1 for h in okunan[o0:o1] if h in TURKCE_HARFLER)
    return hata


def sorular_metni(sonuc: OkumaSonucu) -> list[str]:
    return [f"{s.etiket} {s.asil_metin}".strip() for s in sonuc.sorular]


def beklenen_oku(dosya: Path) -> list[str] | None:
    yol = dosya.with_name(dosya.name + ".beklenen.txt")
    if not yol.is_file():
        return None
    return [s.strip() for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


# --- Onizleme --------------------------------------------------------------------------------


def onizleme_ciz(goruntu: np.ndarray, sayfa: SayfaSonucu, dpi: int) -> np.ndarray:
    renkli = cv2.cvtColor(goruntu, cv2.COLOR_GRAY2BGR)
    katman = renkli.copy()
    olcek = dpi / 25.4

    def px(x_mm: float, y_mm: float) -> tuple[int, int]:
        return round(x_mm * olcek), round(y_mm * olcek)

    for sira, p in enumerate(sayfa.parcalar, start=1):
        tur = "sabit" if p.sabit else p.tur
        renk = RENKLER[tur]
        a = px(p.x_mm, p.y_mm)
        b = px(p.x_mm + p.genislik_mm, p.y_mm + p.yukseklik_mm)
        cv2.rectangle(katman, a, b, renk, -1)
        cv2.rectangle(renkli, a, b, renk, 3)
        etiket = f"{sira}" + (f" S{p.soru_sira}" if p.tur == "soru" else "")
        cv2.putText(renkli, etiket, (a[0] + 4, max(30, a[1] - 6)), cv2.FONT_HERSHEY_SIMPLEX, 1.0, renk, 2, cv2.LINE_AA)
    for k in sayfa.atilan_cizgiler:
        cv2.rectangle(renkli, px(k.x0, k.y0), px(k.x1, k.y1), RENKLER["atilan"], 4)
    return cv2.addWeighted(katman, 0.18, renkli, 0.82, 0)


# --- Calistirma ------------------------------------------------------------------------------


def kagidi_olc(dosya: Path, cikti: Path) -> dict:
    icerik = dosya.read_bytes()
    satir: dict = {"dosya": dosya.name}
    bas = time.perf_counter()
    try:
        tur = okuyucu.dosya_turunu_bul(dosya.name, icerik)
        sonuc = okuyucu.dosyayi_oku(icerik, tur)
    except ApiHatasi as hata:
        satir.update(sure_sn=time.perf_counter() - bas, hata=f"{hata.kod}: {hata.mesaj}")
        return satir
    satir["sure_sn"] = time.perf_counter() - bas
    okunan = sorular_metni(sonuc)
    beklenen = beklenen_oku(dosya)
    satir["soru"] = f"{len(okunan)}/{len(beklenen)}" if beklenen is not None else str(len(okunan))
    satir["elle"] = sum(1 for s in sonuc.sorular if s.elle_kontrol)
    if beklenen is not None:
        b, o = "\n".join(beklenen), "\n".join(okunan)
        satir["sayi_hatasi"] = sayi_hatasi(b, o)
        satir["tr_harf_hatasi"] = turkce_harf_hatasi(b, o)
    cikti.mkdir(parents=True, exist_ok=True)
    for sayfa, goruntu in zip(sonuc.sayfalar, sonuc.goruntuler, strict=True):
        yol = cikti / f"{dosya.stem}-s{sayfa.no}.png"
        cv2.imwrite(str(yol), onizleme_ciz(goruntu, sayfa, sonuc.dpi))
    satir["okunan"] = okunan
    return satir


def tablo_bas(satirlar: list[dict]) -> None:
    basliklar = ["dosya", "soru", "sayi_hatasi", "tr_harf_hatasi", "elle", "sure_sn"]
    hucreler = []
    for s in satirlar:
        hucreler.append(
            [
                s["dosya"],
                s.get("soru", "-"),
                str(s.get("sayi_hatasi", "-")),
                str(s.get("tr_harf_hatasi", "-")),
                str(s.get("elle", "-")),
                f"{s['sure_sn']:.1f}",
            ]
        )
    genislik = [max(len(b), *(len(h[i]) for h in hucreler)) for i, b in enumerate(basliklar)]
    print(" | ".join(b.ljust(g) for b, g in zip(basliklar, genislik)))
    print("-+-".join("-" * g for g in genislik))
    for h in hucreler:
        print(" | ".join(d.ljust(g) for d, g in zip(h, genislik)))
    olculen = [s for s in satirlar if "sayi_hatasi" in s]
    if olculen:
        print(
            f"\nToplam: sayi hatasi {sum(s['sayi_hatasi'] for s in olculen)}, "
            f"Turkce harf hatasi {sum(s['tr_harf_hatasi'] for s in olculen)} "
            f"({len(olculen)} kagit), ortalama sure {np.mean([s['sure_sn'] for s in satirlar]):.1f} sn"
        )
    for s in satirlar:
        if "hata" in s:
            print(f"\n{s['dosya']}: {s['hata']}")


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ayristirici.add_argument("klasor", type=Path, help="Kagitlarin bulundugu klasor")
    ayristirici.add_argument("--cikti", type=Path, help="Onizleme klasoru (varsayilan: KLASOR/onizleme)")
    ayristirici.add_argument("--metin", action="store_true", help="Okunan soru metinlerini de yaz")
    args = ayristirici.parse_args(argv)

    dosyalar = sorted(p for p in args.klasor.iterdir() if p.suffix.lower() in UZANTILAR)
    if not dosyalar:
        print(f"{args.klasor} icinde .jpg/.png/.pdf yok.")
        return 1
    cikti = args.cikti or args.klasor / "onizleme"

    if ocr.ocr_kullanilabilir():
        bas = time.perf_counter()
        model = ocr.yuklu_tanima_modeli()
        print(f"OCR modeli: {model} (yukleme {time.perf_counter() - bas:.1f} sn)\n")
    else:
        print("OCR kurulu degil: yalnizca metin katmanli PDF'ler okunur.\n")

    satirlar = [kagidi_olc(d, cikti) for d in dosyalar]
    tablo_bas(satirlar)
    if args.metin:
        for s in satirlar:
            print(f"\n## {s['dosya']}")
            for m in s.get("okunan", []):
                print(f"  {m}")
    print(f"\nOnizlemeler: {cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
