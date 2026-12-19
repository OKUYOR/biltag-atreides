"""Uydurma Word kâğıtları (python-docx ile). Gerçek öğrenci bilgisi veya ders kitabı sayfası yok."""

from __future__ import annotations

import io

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Pt
from PIL import Image

S1 = "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"
S2 = "Bir kitaplıkta 36 kitap var. 9 kitap daha eklenirse kaç kitap olur?"
S3 = "Aşağıdaki şekilde kaç üçgen vardır?"
S4 = "Elif'in 25 kalemi vardı. 8 kalem kaybetti. Kaç kalemi kaldı?"
S5 = "Bir sınıfta 12 kız ve 14 erkek öğrenci vardır. Sınıfta kaç öğrenci vardır?"


def png_bayt() -> bytes:
    akis = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 30, 30)).save(akis, format="PNG")
    return akis.getvalue()


def kagidi_kur(*, otomatik_numara: bool = False) -> Document:
    """Başlık, ad satırı, sorular, şıklar, tablo içinde soru, resim, alt bilgi.

    Elle numaralı kâğıtta 1., 2. ve 3. soru gövdede, 4. soru tablo hücresindedir.
    ``otomatik_numara`` ise gövdedeki sorular "List Number" stiliyle numaralanır.
    """
    d = Document()
    d.add_heading("Matematik Etkinliği", level=1)
    d.add_paragraph("Ad Soyad: ..........................  Sınıf: ........")

    def soru(metin: str, no: int, punto: float | None = None):
        p = d.add_paragraph(style="List Number") if otomatik_numara else d.add_paragraph()
        r = p.add_run(metin if otomatik_numara else f"{no}. {metin}")
        if punto:
            r.font.size = Pt(punto)
        return p

    soru(S1, 1, punto=12)
    d.add_paragraph("A) 33   B) 63   C) 23")
    soru(S2, 2, punto=20)
    d.add_paragraph("Cevap: ..........")
    d.add_picture(io.BytesIO(png_bayt()))
    d.add_paragraph("Şekle bakarak aşağıdaki soruyu cevaplayın.")
    soru(S5, 3)
    tablo = d.add_table(rows=1, cols=2)
    tablo.cell(0, 0).text = "Sıra"
    tablo.cell(0, 1).text = f"4. {S4}"
    d.sections[0].footer.paragraphs[0].text = "Okul Matematik Kulübü"
    return d


def bayta(d: Document) -> bytes:
    akis = io.BytesIO()
    d.save(akis)
    return akis.getvalue()


def resimli_soru_ekle(d: Document, metin: str, no: int):
    """İçinde resim olan soru paragrafı: yeniden yazılırsa resim kaybolur, o yüzden atlanmalı."""
    p = d.add_paragraph()
    p.add_run(f"{no}. {metin}")
    p.add_run().add_picture(io.BytesIO(png_bayt()))
    return p


# --- Metin kutulu, iki sütunlu kâğıt ---------------------------------------------------------

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_V = "urn:schemas-microsoft-com:vml"
_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
KUTU_GENISLIGI_PT = 250


def _kutu_paragraflari(satirlar: list[str]) -> str:
    return "".join(
        f'<w:p><w:r><w:t xml:space="preserve">{s}</w:t></w:r></w:p>' if s else "<w:p/>" for s in satirlar
    )


def _vml_kutu(satirlar: list[str], sol_pt: float) -> str:
    return (
        f'<w:pict><v:shape type="#_x0000_t202" style="position:absolute;margin-left:{sol_pt}pt;'
        f'margin-top:0;width:{KUTU_GENISLIGI_PT}pt;height:60pt">'
        f'<v:textbox inset="0,0,0,0"><w:txbxContent>{_kutu_paragraflari(satirlar)}</w:txbxContent>'
        "</v:textbox></v:shape></w:pict>"
    )


def vml_kutu_ekle(d: Document, satirlar: list[str], sol_pt: float = 0) -> None:
    """Eski Word kutusu: yalnızca VML (``w:pict/v:shape/v:textbox``). Boş satır boş paragraftır."""
    p = d.add_paragraph()
    p._p.append(parse_xml(f'<w:r xmlns:w="{_W}" xmlns:v="{_V}">{_vml_kutu(satirlar, sol_pt)}</w:r>'))


def drawingml_kutu_ekle(d: Document, satirlar: list[str]) -> None:
    """Yeni Word kutusu: ``mc:Choice`` (DrawingML) ve aynı metinli ``mc:Fallback`` (VML)."""
    cx = KUTU_GENISLIGI_PT * 12700
    p = d.add_paragraph()
    p._p.append(parse_xml(
        f'<w:r xmlns:w="{_W}" xmlns:v="{_V}" xmlns:mc="{_MC}" xmlns:wp="{_WP}" xmlns:a="{_A}" '
        f'xmlns:wps="{_WPS}"><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing>'
        f'<wp:anchor><wp:extent cx="{cx}" cy="762000"/><a:graphic>'
        f'<a:graphicData uri="{_WPS}"><wps:wsp><wps:txbx><w:txbxContent>'
        f'{_kutu_paragraflari(satirlar)}</w:txbxContent></wps:txbx>'
        '<wps:bodyPr lIns="0" rIns="0"/></wps:wsp></a:graphicData></a:graphic></wp:anchor>'
        f"</w:drawing></mc:Choice><mc:Fallback>{_vml_kutu(satirlar, 0)}</mc:Fallback>"
        "</mc:AlternateContent></w:r>"
    ))


K1_A = "Bir kitaplıkta 36 kitap var ve"
K1_B = "9 kitap daha eklenirse kaç kitap olur?"
K2 = "Elif'in 25 kalemi vardı. 8 kalem kaybetti. Kaç kalemi kaldı?"


def kutulu_kagidi_kur(ciplak_etiket: str = "2)") -> Document:
    """İki sütunlu, soruları metin kutusunda uydurma kâğıt; kutular dosyada karışık sırada.

    Sıra: 3. soru kutusu, 1. soru kutusu (iki paragraf), ayrı "10 puan" kutusu, yalnız
    numaralı 2. soru kutusu ("2)", boş satır, metin), gövdede 4. soru.
    Beklenen: 1) K1_A + K1_B, 2) K2, 3) S5, 4. S1.
    """
    d = Document()
    d.add_paragraph("Matematik Etkinliği")
    d.add_paragraph("Ad Soyad: ..........................  Sınıf: ........")
    vml_kutu_ekle(d, [f"3) {S5}"], sol_pt=270)
    vml_kutu_ekle(d, [f"1) {K1_A}", K1_B])
    vml_kutu_ekle(d, ["10 puan"], sol_pt=200)
    vml_kutu_ekle(d, [ciplak_etiket, "", K2])
    d.add_paragraph(f"4. {S1}")
    return d


def formullu_soru_ekle(d: Document, metin: str, no: int):
    """İçinde OMML formülü olan soru paragrafı."""
    p = d.add_paragraph()
    p.add_run(f"{no}. {metin}")
    p._p.append(parse_xml(
        f'<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" {nsdecls("w")}>'
        '<m:r><m:t>x+1</m:t></m:r></m:oMath>'
    ))
    return p
