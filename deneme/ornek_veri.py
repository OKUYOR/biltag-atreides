"""Boş veritabanına uydurma örnek veri ekler: 1 öğretmen, farklı ayarlı 2 öğrenci, uydurma BEP.

Bütün bilgiler uydurmadır; gerçek kişi bilgisi yoktur (AGENTS.md kural 7).

Kullanım (repo kökünden):
    python deneme/ornek_veri.py

Ayarlar ortamdan okunur (``VERI_KLASORU``, ``BEP_SIFRE_ANAHTARI``). Öğretmen parolası
koda yazılmaz: ``ORNEK_PAROLA`` verilmişse o kullanılır, yoksa rastgele üretilip ekrana
bir kez yazılır. Örnek öğretmen zaten varsa hiçbir şey değiştirilmez.
"""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.ayarlar import Ayarlar, ayarlari_oku  # noqa: E402
from app.db import motor_olustur, tablolari_olustur  # noqa: E402
from app.guvenlik import ogretmen_kaydet, ogretmeni_eposta_ile_bul  # noqa: E402
from app.modeller import BepBelgesi, Ogrenci, OgrenciAyarlari  # noqa: E402
from app.ogrenci import bep  # noqa: E402

ORNEK_EPOSTA = "ogretmen@ornek.test"
ORNEK_OGRETMEN = "Örnek Öğretmen"

OGRENCILER = [
    {
        "ad": "Öğrenci A",
        "sinif": 3,
        "ayarlar": {"max_kelime": 10, "yazi_tipi": "arial", "punto": 14, "renkli_hece": False, "opendyslexic": False},
        "bep": True,
    },
    {
        "ad": "Öğrenci B",
        "sinif": 4,
        "ayarlar": {"max_kelime": 6, "yazi_tipi": "verdana", "punto": 16, "renkli_hece": True, "opendyslexic": True},
        "bep": False,
    },
]


def uydurma_bep_pdf() -> bytes:
    """Tek sayfalık, elle kurulmuş geçerli bir PDF. İçeriği uydurmadır."""
    yazi = b"BT /F1 14 Tf 72 760 Td (Uydurma BEP belgesi - ornek veri) Tj ET"
    nesneler = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(yazi)).encode() + b" >>\nstream\n" + yazi + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    cikti = bytearray(b"%PDF-1.4\n")
    konumlar = []
    for no, nesne in enumerate(nesneler, start=1):
        konumlar.append(len(cikti))
        cikti += f"{no} 0 obj\n".encode() + nesne + b"\nendobj\n"
    xref = len(cikti)
    cikti += f"xref\n0 {len(nesneler) + 1}\n0000000000 65535 f \n".encode()
    for konum in konumlar:
        cikti += f"{konum:010d} 00000 n \n".encode()
    cikti += f"trailer\n<< /Size {len(nesneler) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(cikti)


def ornek_veri_ekle(ayarlar: Ayarlar, parola: str) -> bool:
    """Eklediyse True, örnek öğretmen zaten varsa False döner."""
    ayarlar.veri_klasoru.mkdir(parents=True, exist_ok=True)
    motor = motor_olustur(ayarlar.veritabani_url)
    yazilan_dosyalar: list[str] = []
    try:
        tablolari_olustur(motor)
        with sessionmaker(bind=motor)() as db:
            if ogretmeni_eposta_ile_bul(db, ORNEK_EPOSTA) is not None:
                return False
            ogretmen = ogretmen_kaydet(db, ORNEK_OGRETMEN, ORNEK_EPOSTA, parola)
            try:
                for bilgi in OGRENCILER:
                    ogrenci = Ogrenci(ogretmen_id=ogretmen.id, ad=bilgi["ad"], sinif=bilgi["sinif"])
                    ogrenci.ayarlar = OgrenciAyarlari(**bilgi["ayarlar"])
                    if bilgi["bep"]:
                        icerik = uydurma_bep_pdf()
                        yol = bep.sifreli_yaz(ayarlar, icerik)
                        yazilan_dosyalar.append(yol)
                        ogrenci.bep_belgesi = BepBelgesi(
                            dosya_adi="bep-ornek.pdf", sifreli_yol=yol, boyut=len(icerik)
                        )
                    db.add(ogrenci)
                db.commit()
            except BaseException:
                # Öğretmen yalnızca flush edildi; rollback onu da geri alır.
                db.rollback()
                for yol in yazilan_dosyalar:
                    bep.dosyayi_sil(ayarlar, yol)
                raise
        return True
    finally:
        motor.dispose()


def main() -> int:
    ayarlar = ayarlari_oku()
    if not ayarlar.BEP_SIFRE_ANAHTARI.strip():
        print("BEP_SIFRE_ANAHTARI tanımlı değil; uydurma BEP belgesi şifrelenemez.", file=sys.stderr)
        print("Değişkeni .env dosyasında veya ortamda tanımlayıp yeniden çalıştırın.", file=sys.stderr)
        return 1
    parola = os.environ.get("ORNEK_PAROLA") or secrets.token_urlsafe(12)
    if not ornek_veri_ekle(ayarlar, parola):
        print(f"Örnek öğretmen ({ORNEK_EPOSTA}) zaten var; hiçbir şey değiştirilmedi.")
        return 0
    print(f"Örnek veri eklendi: {ayarlar.veritabani_yolu}")
    print(f"  Öğretmen: {ORNEK_EPOSTA}")
    if not os.environ.get("ORNEK_PAROLA"):
        print(f"  Parola:   {parola}  (bir kez gösterilir)")
    print("  Öğrenciler: Öğrenci A (3. sınıf, BEP belgeli), Öğrenci B (4. sınıf)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
