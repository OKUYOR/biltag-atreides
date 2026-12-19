"""Özgün Word dosyasının kopyasında yalnızca değişen soruların paragraflarını yeniden yazar.

Başlık, resim, tablo, kenar boşluğu ve sayfa düzenine dokunulmaz. Soru paragrafında
``pPr`` (otomatik numara dahil) ve yer imleri korunur; yalnızca run'lar yenilenir.
Her cümle ayrı satırdır (``w:br``), satır aralığı 1,5'tir, punto öğrencinin ayarı ile
özgün puntonun büyüğüdür. Öğrenci adı dosyaya hiçbir yerde yazılmaz.
"""

from __future__ import annotations

import copy
import io

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from app.semalar import ApiHatasi
from app.word import belge

ISARET = "\u25a1"  # □
YAZI_TIPLERI = {"arial": "Arial", "verdana": "Verdana"}
ISARET_PUNTO = 8

BOZUK_MESAJI = "Word dosyası işlenemedi. Kâğıdı yeniden yükleyin."
_KORUNAN_COCUKLAR = {qn("w:pPr"), qn("w:bookmarkStart"), qn("w:bookmarkEnd")}


def _paragrafi_bosalt(p) -> None:
    for cocuk in list(p):
        if cocuk.tag not in _KORUNAN_COCUKLAR:
            p.remove(cocuk)


def _tema_ozniteliklerini_at(rfonts) -> None:
    """``asciiTheme`` gibi öznitelikler ``ascii``'yi sessizce geçersiz kılar; kaldırılır."""
    for ad in list(rfonts.attrib):
        if ad.endswith("Theme"):
            del rfonts.attrib[ad]


def _run_ekle(p, metin: str, rpr_ornegi, yazi_tipi: str, yarim_punto: float) -> None:
    run_elemani = OxmlElement("w:r")
    if rpr_ornegi is not None:
        run_elemani.append(copy.deepcopy(rpr_ornegi))
    p.append(run_elemani)
    run = Run(run_elemani, Paragraph(p, None))
    run.font.name = yazi_tipi  # ascii ve hAnsi
    run.font.size = Pt(yarim_punto / 2)
    rpr = run_elemani.find(qn("w:rPr"))
    rfonts = rpr.find(qn("w:rFonts"))
    _tema_ozniteliklerini_at(rfonts)
    rfonts.set(qn("w:cs"), yazi_tipi)
    rfonts.set(qn("w:eastAsia"), yazi_tipi)
    sz = rpr.find(qn("w:sz"))
    for eski in rpr.findall(qn("w:szCs")):
        rpr.remove(eski)
    sz_cs = OxmlElement("w:szCs")
    sz_cs.set(qn("w:val"), sz.get(qn("w:val")))
    sz.addnext(sz_cs)
    run.text = metin  # "\n" -> w:br, "\t" -> w:tab


def _ozetler_uyuyor_mu(paragraflar: list, kayit: dict) -> bool:
    for adres in kayit["paragraflar"]:
        i = adres["i"]
        if i >= len(paragraflar) or belge.metin_ozeti(belge.paragraf_metni(paragraflar[i])) != adres["ozet"]:
            return False
    return True


def _soruyu_yaz(kagit, paragraflar: list, kayit: dict, cumleler: list[str], ayarlar: dict) -> None:
    ilk = paragraflar[kayit["paragraflar"][0]["i"]]
    ozgun_yarim = belge.ozgun_yarim_punto(kagit, ilk)
    yarim_punto = max(float(ayarlar["punto"]) * 2, ozgun_yarim)
    yazi_tipi = YAZI_TIPLERI.get(ayarlar.get("yazi_tipi", "arial"), "Arial")
    ilk_run = next(iter(ilk.xpath("./w:r")), None)
    rpr_ornegi = ilk_run.find(qn("w:rPr")) if ilk_run is not None else None

    metin = "\n".join(cumleler)
    if not kayit["otomatik"]:
        metin = f"{kayit['etiket']}{kayit['ayirici']}{metin}"

    _paragrafi_bosalt(ilk)
    Paragraph(ilk, None).paragraph_format.line_spacing = 1.5
    _run_ekle(ilk, metin, rpr_ornegi, yazi_tipi, yarim_punto)

    # Birden çok paragrafa yayılan soruda yeni metnin tamamı ilk paragrafa yazılır, kalanlar
    # boşaltılır (PDF kuralıyla aynı). Boş paragraf numara göstermesin diye numPr kaldırılır.
    for adres in kayit["paragraflar"][1:]:
        p = paragraflar[adres["i"]]
        _paragrafi_bosalt(p)
        ppr = p.find(qn("w:pPr"))
        if ppr is not None:
            for np_ in ppr.findall(qn("w:numPr")):
                ppr.remove(np_)


def _altbilgileri_isaretle(kagit, isaret_no: int) -> None:
    """Kullanılan her alt bilgiye küçük □ ve sıra numarası ekler (öğrenci adı yok).

    Bağlı (öncekinden miras alan) alt bilgiye ayrıca yazılmaz; ilk bölümde ise python-docx
    tanımı oluşturur. Aynı alt bilgiyi paylaşan bölümlerde işaret bir kez yazılır.
    """
    tek_cift = kagit.settings.odd_and_even_pages_header_footer
    yazilanlar: list = []
    for sira, bolum in enumerate(kagit.sections):
        adaylar = [bolum.footer]
        if bolum.different_first_page_header_footer:
            adaylar.append(bolum.first_page_footer)
        if tek_cift:
            adaylar.append(bolum.even_page_footer)
        for altbilgi in adaylar:
            if altbilgi.is_linked_to_previous and sira != 0:
                continue
            eleman = altbilgi._element
            if any(eleman is y for y in yazilanlar):
                continue
            yazilanlar.append(eleman)
            paragraf = altbilgi.add_paragraph()
            paragraf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run = paragraf.add_run(f"{ISARET} {isaret_no}")
            run.font.name = "Arial"
            run.font.size = Pt(ISARET_PUNTO)


def word_olustur(
    icerik: bytes, eslesme: dict, cumleler: dict[str, list[str]], ayarlar: dict, isaret_no: int
) -> bytes:
    """Özgün dosyanın kopyasını üretir.

    ``cumleler``: soru kimliği → yeni cümleler; yalnızca değişen sorular verilir. Eşlemede
    ``guvenli: false`` olan soru verilse bile değiştirilmez. Paragraf özeti uymazsa (dosya
    eşlemeden sonra değişmiş) hiçbir şey yazılmaz, 500 döner; yanlış paragrafa yazılmaz.
    """
    kagit = belge.belgeyi_ac(icerik)
    paragraflar = belge.paragraflar(kagit)
    if len(paragraflar) != eslesme["paragraf_sayisi"]:
        raise ApiHatasi(500, "WORD_ESLESME_BOZUK", BOZUK_MESAJI)
    for soru_id, yeni in cumleler.items():
        kayit = eslesme["sorular"].get(soru_id)
        if kayit is None or not kayit["guvenli"] or not yeni:
            continue
        if not _ozetler_uyuyor_mu(paragraflar, kayit):
            raise ApiHatasi(500, "WORD_ESLESME_BOZUK", BOZUK_MESAJI)
        _soruyu_yaz(kagit, paragraflar, kayit, yeni, ayarlar)
    _altbilgileri_isaretle(kagit, isaret_no)
    cikti = io.BytesIO()
    kagit.save(cikti)
    return cikti.getvalue()
