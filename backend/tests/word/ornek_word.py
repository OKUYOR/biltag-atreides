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


def formullu_soru_ekle(d: Document, metin: str, no: int):
    """İçinde OMML formülü olan soru paragrafı."""
    p = d.add_paragraph()
    p.add_run(f"{no}. {metin}")
    p._p.append(parse_xml(
        f'<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" {nsdecls("w")}>'
        '<m:r><m:t>x+1</m:t></m:r></m:oMath>'
    ))
    return p
