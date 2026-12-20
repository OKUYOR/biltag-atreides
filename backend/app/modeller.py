"""11 tablo. Ad ve alanlar docs/04-veritabani-tasarimi.md ile birebir aynıdır.

Kimlikler uuid4 metni, zamanlar UTC'dir. Öğrenci tablosunda tanı alanı yoktur
ve olmayacaktır (docs/04, bütünlük kuralı 2).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Taban


def uuid4_metni() -> str:
    return str(uuid.uuid4())


def simdi_utc() -> datetime:
    return datetime.now(UTC)


class UtcZaman(TypeDecorator):
    """Zamanı UTC olarak saklar ve UTC bilgisiyle geri verir.

    SQLite saat dilimi tutmaz; yazarken UTC'ye çevrilip saklanır, okurken
    UTC bilgisi geri eklenir. Saat dilimsiz zaman kabul edilmez.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, deger: datetime | None, dialect) -> datetime | None:
        if deger is None:
            return None
        if deger.tzinfo is None:
            raise ValueError("Saat dilimi olmayan zaman kaydedilemez; UTC kullanın.")
        return deger.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, deger: datetime | None, dialect) -> datetime | None:
        if deger is None:
            return None
        if deger.tzinfo is None:
            return deger.replace(tzinfo=UTC)
        return deger.astimezone(UTC)


def _secenekler(alan: str, degerler: tuple[str, ...], ad: str) -> CheckConstraint:
    liste = ", ".join(f"'{d}'" for d in degerler)
    return CheckConstraint(f"{alan} IN ({liste})", name=ad)


def _kimlik() -> Mapped[str]:
    return mapped_column(String(36), primary_key=True, default=uuid4_metni)


def _yabanci(hedef: str, **ek: Any) -> Mapped[str]:
    return mapped_column(
        String(36), ForeignKey(hedef, ondelete="CASCADE"), nullable=False, index=True, **ek
    )


# Belgedeki seçenek listeleri
PROFILLER = ("okuma_destegi",)
YAZI_TIPLERI = ("arial", "verdana")
DERSLER = ("matematik",)
KAYNAKLAR = ("fotograf", "docx", "pdf")
KAGIT_DURUMLARI = ("metin_onayi", "metin_onaylandi", "uyarlaniyor", "hazir")
UYARLANMIS_KAGIT_DURUMLARI = ("onaya_hazir", "durduruldu", "onaylandi")
UYARLANMIS_SORU_DURUMLARI = ("gecti", "durduruldu")
SONUCLAR = ("dogru", "yanlis", "bos")
AMACLAR = ("uyarlama", "islem_cikarma", "uyari")


# --- Hesap ---------------------------------------------------------------


class Ogretmen(Taban):
    __tablename__ = "ogretmenler"

    id: Mapped[str] = _kimlik()
    eposta: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    parola_ozeti: Mapped[str] = mapped_column(Text, nullable=False)
    ad: Mapped[str] = mapped_column(String(200), nullable=False)
    olusturma: Mapped[datetime] = mapped_column(UtcZaman, nullable=False, default=simdi_utc)

    oturumlar: Mapped[list[Oturum]] = relationship(
        back_populates="ogretmen", cascade="all, delete-orphan", passive_deletes=True
    )
    ogrenciler: Mapped[list[Ogrenci]] = relationship(
        back_populates="ogretmen", cascade="all, delete-orphan", passive_deletes=True
    )
    kagitlar: Mapped[list[Kagit]] = relationship(
        back_populates="ogretmen", cascade="all, delete-orphan", passive_deletes=True
    )
    api_kayitlari: Mapped[list[ApiKaydi]] = relationship(
        back_populates="ogretmen", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:  # parola özeti görünmesin
        return f"Ogretmen(id={self.id!r})"


class Oturum(Taban):
    __tablename__ = "oturumlar"

    id: Mapped[str] = _kimlik()
    ogretmen_id: Mapped[str] = _yabanci("ogretmenler.id")
    jeton_ozeti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    bitis: Mapped[datetime] = mapped_column(UtcZaman, nullable=False)
    olusturma: Mapped[datetime] = mapped_column(UtcZaman, nullable=False, default=simdi_utc)

    ogretmen: Mapped[Ogretmen] = relationship(back_populates="oturumlar")

    def __repr__(self) -> str:  # jeton özeti görünmesin
        return f"Oturum(id={self.id!r})"


# --- Öğrenci -------------------------------------------------------------


class Ogrenci(Taban):
    """Tanı alanı YOKTUR; eklenmez."""

    __tablename__ = "ogrenciler"

    id: Mapped[str] = _kimlik()
    ogretmen_id: Mapped[str] = _yabanci("ogretmenler.id")
    ad: Mapped[str] = mapped_column(String(200), nullable=False)
    sinif: Mapped[int] = mapped_column(Integer, nullable=False)
    olusturma: Mapped[datetime] = mapped_column(UtcZaman, nullable=False, default=simdi_utc)

    ogretmen: Mapped[Ogretmen] = relationship(back_populates="ogrenciler")
    ayarlar: Mapped[OgrenciAyarlari | None] = relationship(
        back_populates="ogrenci",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    bep_belgesi: Mapped[BepBelgesi | None] = relationship(
        back_populates="ogrenci",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    uyarlanmis_kagitlar: Mapped[list[UyarlanmisKagit]] = relationship(
        back_populates="ogrenci", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:  # öğrenci adı loglara düşmesin
        return f"Ogrenci(id={self.id!r})"


class OgrenciAyarlari(Taban):
    __tablename__ = "ogrenci_ayarlari"
    __table_args__ = (
        _secenekler("profil", PROFILLER, "ck_ogrenci_ayarlari_profil"),
        _secenekler("yazi_tipi", YAZI_TIPLERI, "ck_ogrenci_ayarlari_yazi_tipi"),
    )

    ogrenci_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ogrenciler.id", ondelete="CASCADE"), primary_key=True
    )
    profil: Mapped[str] = mapped_column(
        String(40), nullable=False, default="okuma_destegi", server_default="okuma_destegi"
    )
    max_kelime: Mapped[int] = mapped_column(
        Integer, nullable=False, default=10, server_default=text("10")
    )
    yazi_tipi: Mapped[str] = mapped_column(
        String(20), nullable=False, default="arial", server_default="arial"
    )
    punto: Mapped[int] = mapped_column(Integer, nullable=False, default=14, server_default=text("14"))
    satir_araligi: Mapped[float] = mapped_column(
        Float, nullable=False, default=1.5, server_default=text("1.5")
    )
    renkli_hece: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    opendyslexic: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    # Sonradan eklenen sütunlar db.EKLENEN_SUTUNLAR listesinde de durur.
    harf_araligi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    kalin_sayilar: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    cumle_boslugu: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    guncelleme: Mapped[datetime] = mapped_column(
        UtcZaman, nullable=False, default=simdi_utc, onupdate=simdi_utc
    )

    ogrenci: Mapped[Ogrenci] = relationship(back_populates="ayarlar")


class BepBelgesi(Taban):
    __tablename__ = "bep_belgeleri"

    id: Mapped[str] = _kimlik()
    ogrenci_id: Mapped[str] = _yabanci("ogrenciler.id", unique=True)
    dosya_adi: Mapped[str] = mapped_column(String(255), nullable=False)
    sifreli_yol: Mapped[str] = mapped_column(Text, nullable=False)
    boyut: Mapped[int] = mapped_column(Integer, nullable=False)
    yukleme: Mapped[datetime] = mapped_column(UtcZaman, nullable=False, default=simdi_utc)

    ogrenci: Mapped[Ogrenci] = relationship(back_populates="bep_belgesi")


# --- Kâğıt ---------------------------------------------------------------


class Kagit(Taban):
    """Özgün dosya en çok ``OZGUN_SAAT`` saat tutulur (docs/04, bütünlük kuralı 6).

    ``ozgun_silinme`` geçince özgün dosya ve sayfa görüntüleri silinir;
    ``ozgun_yol`` ve ``sayfalar`` boşaltılır, metinler ve uyarlamalar kalır.
    Word kaynaklı kâğıtta ``sayfalar`` boştur.
    """

    __tablename__ = "kagitlar"
    __table_args__ = (
        _secenekler("ders", DERSLER, "ck_kagitlar_ders"),
        _secenekler("kaynak", KAYNAKLAR, "ck_kagitlar_kaynak"),
        _secenekler("durum", KAGIT_DURUMLARI, "ck_kagitlar_durum"),
    )

    id: Mapped[str] = _kimlik()
    ogretmen_id: Mapped[str] = _yabanci("ogretmenler.id")
    baslik: Mapped[str] = mapped_column(String(300), nullable=False)
    sinif: Mapped[int] = mapped_column(Integer, nullable=False)
    ders: Mapped[str] = mapped_column(
        String(40), nullable=False, default="matematik", server_default="matematik"
    )
    kaynak: Mapped[str] = mapped_column(String(20), nullable=False)
    durum: Mapped[str] = mapped_column(
        String(30), nullable=False, default="metin_onayi", server_default="metin_onayi"
    )
    # Sayfa parçaları (docs/11, bölüm 4)
    sayfalar: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    ozgun_yol: Mapped[str | None] = mapped_column(Text, nullable=True)
    ozgun_silinme: Mapped[datetime | None] = mapped_column(UtcZaman, nullable=True)
    olusturma: Mapped[datetime] = mapped_column(UtcZaman, nullable=False, default=simdi_utc)

    ogretmen: Mapped[Ogretmen] = relationship(back_populates="kagitlar")
    sorular: Mapped[list[Soru]] = relationship(
        back_populates="kagit",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Soru.sira",
    )
    uyarlanmis_kagitlar: Mapped[list[UyarlanmisKagit]] = relationship(
        back_populates="kagit", cascade="all, delete-orphan", passive_deletes=True
    )


class Soru(Taban):
    __tablename__ = "sorular"
    __table_args__ = (UniqueConstraint("kagit_id", "sira", name="uq_sorular_kagit_sira"),)

    id: Mapped[str] = _kimlik()
    kagit_id: Mapped[str] = _yabanci("kagitlar.id")
    sira: Mapped[int] = mapped_column(Integer, nullable=False)
    # Kâğıttaki soru etiketi ("1." gibi); yeni metnin başına aynen yazılır.
    etiket: Mapped[str] = mapped_column(Text, nullable=False)
    asil_metin: Mapped[str] = mapped_column(Text, nullable=False)
    siklar: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    # 1 ise soru değişmez, özgün görüntüsüyle basılır.
    atla: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    # İşlem ve cevap, metin onayından sonra hesaplanır; o ana kadar ve
    # atlanan soruda boştur.
    asil_islem: Mapped[str | None] = mapped_column(Text, nullable=True)
    asil_cevap: Mapped[str | None] = mapped_column(Text, nullable=True)

    kagit: Mapped[Kagit] = relationship(back_populates="sorular")
    uyarlanmis_sorular: Mapped[list[UyarlanmisSoru]] = relationship(
        back_populates="soru", cascade="all, delete-orphan", passive_deletes=True
    )


class UyarlanmisKagit(Taban):
    __tablename__ = "uyarlanmis_kagitlar"
    __table_args__ = (
        UniqueConstraint("kagit_id", "ogrenci_id", name="uq_uyarlanmis_kagitlar_kagit_ogrenci"),
        _secenekler("durum", UYARLANMIS_KAGIT_DURUMLARI, "ck_uyarlanmis_kagitlar_durum"),
    )

    id: Mapped[str] = _kimlik()
    kagit_id: Mapped[str] = _yabanci("kagitlar.id")
    ogrenci_id: Mapped[str] = _yabanci("ogrenciler.id")
    isaret_no: Mapped[int] = mapped_column(Integer, nullable=False)
    # Üretim anındaki ayarların kopyası
    ayarlar: Mapped[dict] = mapped_column(JSON, nullable=False)
    durum: Mapped[str] = mapped_column(
        String(20), nullable=False, default="onaya_hazir", server_default="onaya_hazir"
    )
    onay_zamani: Mapped[datetime | None] = mapped_column(UtcZaman, nullable=True)

    kagit: Mapped[Kagit] = relationship(back_populates="uyarlanmis_kagitlar")
    ogrenci: Mapped[Ogrenci] = relationship(back_populates="uyarlanmis_kagitlar")
    sorular: Mapped[list[UyarlanmisSoru]] = relationship(
        back_populates="uyarlanmis_kagit", cascade="all, delete-orphan", passive_deletes=True
    )


class UyarlanmisSoru(Taban):
    __tablename__ = "uyarlanmis_sorular"
    __table_args__ = (
        _secenekler("durum", UYARLANMIS_SORU_DURUMLARI, "ck_uyarlanmis_sorular_durum"),
    )

    id: Mapped[str] = _kimlik()
    uyarlanmis_kagit_id: Mapped[str] = _yabanci("uyarlanmis_kagitlar.id")
    soru_id: Mapped[str] = _yabanci("sorular.id")
    metin: Mapped[str] = mapped_column(Text, nullable=False)
    islem: Mapped[str | None] = mapped_column(Text, nullable=True)
    cevap: Mapped[str | None] = mapped_column(Text, nullable=True)
    denetim: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    uyari_notu: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Durdurulan veya üretilemeyen sorunun gerekçesi (docs/11, bölüm 4-5); geçen soruda boştur.
    gerekce: Mapped[str | None] = mapped_column(Text, nullable=True)
    deneme: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default=text("1"))
    durum: Mapped[str] = mapped_column(String(20), nullable=False)
    elle_duzeltildi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    asli_kullanildi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )

    uyarlanmis_kagit: Mapped[UyarlanmisKagit] = relationship(back_populates="sorular")
    soru: Mapped[Soru] = relationship(back_populates="uyarlanmis_sorular")
    cozum_isareti: Mapped[CozumIsareti | None] = relationship(
        back_populates="uyarlanmis_soru",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


# --- Öneri (geçici) ------------------------------------------------------


class CozumIsareti(Taban):
    """Öğretmenin doğru/yanlış/boş işareti (K12). Öneri kararıyla silinir."""

    __tablename__ = "cozum_isaretleri"
    __table_args__ = (_secenekler("sonuc", SONUCLAR, "ck_cozum_isaretleri_sonuc"),)

    id: Mapped[str] = _kimlik()
    uyarlanmis_soru_id: Mapped[str] = _yabanci("uyarlanmis_sorular.id", unique=True)
    sonuc: Mapped[str] = mapped_column(String(20), nullable=False)

    uyarlanmis_soru: Mapped[UyarlanmisSoru] = relationship(back_populates="cozum_isareti")


# --- Sistem --------------------------------------------------------------


class ApiKaydi(Taban):
    """Öğrenci kimliği taşımaz; yalnızca dışarı giden metni tutar."""

    __tablename__ = "api_kayitlari"
    __table_args__ = (_secenekler("amac", AMACLAR, "ck_api_kayitlari_amac"),)

    id: Mapped[str] = _kimlik()
    ogretmen_id: Mapped[str] = _yabanci("ogretmenler.id")
    amac: Mapped[str] = mapped_column(String(30), nullable=False)
    giden_metin: Mapped[str] = mapped_column(Text, nullable=False)
    giden_bayt: Mapped[int] = mapped_column(Integer, nullable=False)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    sure_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    olusturma: Mapped[datetime] = mapped_column(UtcZaman, nullable=False, default=simdi_utc)

    ogretmen: Mapped[Ogretmen] = relationship(back_populates="api_kayitlari")
