"""API ve LLM veri sozlesmesinin Pydantic v2 modelleri.

Kaynak: docs/11-ornek-json.md. Bolum numaralari model docstring'lerinde yazar.
Alan eklemek veya degistirmek gerekirse once belge degisir.

Butun modeller bilinmeyen alani reddeder (extra="forbid"): istekte yazim hatasi,
LLM yanitinda beklenmeyen alan (ornegin "cevap") veya ogrenci bilgisi sizmasi
sessizce gecmez.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
    model_serializer,
    model_validator,
)

# ---------------------------------------------------------------------------
# Hata sozlesmesi (bolum 7)
# ---------------------------------------------------------------------------


class ApiHatasi(Exception):
    """Router ve servislerin firlattigi hata; main.py bunu bolum 7 bicimine cevirir."""

    def __init__(self, durum: int, kod: str, mesaj: str) -> None:
        super().__init__(mesaj)
        self.durum = durum
        self.kod = kod
        self.mesaj = mesaj


class _Sema(BaseModel):
    """Ortak taban: bilinmeyen alan kabul edilmez."""

    model_config = ConfigDict(extra="forbid")


class HataIcerigi(_Sema):
    """Bolum 7: hata govdesinin ici. `mesaj` ogretmene gosterilebilir sade Turkce."""

    kod: str
    mesaj: str


class HataYaniti(_Sema):
    """Bolum 7: butun hata yanitlari (422 dahil) bu bicimdedir."""

    hata: HataIcerigi


# ---------------------------------------------------------------------------
# Ortak tipler
# ---------------------------------------------------------------------------

Kimlik = Annotated[str, StringConstraints(min_length=1, max_length=64)]
"""Kayit kimligi (veritabaninda uuid4 metni; belgedeki orneklerde okunur adlar)."""

Metin = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Ad = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Sinif = Annotated[int, Field(ge=1, le=12)]
Siklar = list[Metin] | None
Cumleler = Annotated[list[Metin], Field(min_length=1)]

MaxKelime = Literal[6, 8, 10]
YaziTipi = Literal["arial", "verdana"]
Punto = Literal[14, 16]
Profil = Literal["okuma_destegi"]
Ders = Literal["matematik"]
Kaynak = Literal["fotograf", "docx", "pdf"]
KagitDurumu = Literal["metin_onayi", "metin_onaylandi", "uyarlaniyor", "hazir"]
UyarlanmisKagitDurumu = Literal["onaya_hazir", "durduruldu", "onaylandi"]
UyarlanmisSoruDurumu = Literal["gecti", "durduruldu"]
Kutu = Literal["bos", "dolu", "belirsiz"]
CozumSonucu = Literal["dogru", "yanlis", "bos"]
ApiAmaci = Literal["uyarlama", "islem_cikarma", "uyari"]
OgrenciIsareti = Literal["\u25a1"]  # □ ; sinif kagidinin ○ isareti ayri uctan gelmez


# ---------------------------------------------------------------------------
# LLM (bolum 1-3)
# ---------------------------------------------------------------------------


class LlmAyarlari(_Sema):
    """Bolum 1: dis API'ye giden tek ayar. Baska ogrenci ayari gonderilmez."""

    max_kelime: MaxKelime


class LlmUyarlamaIstegi(_Sema):
    """Bolum 1: dis LLM API'ye giden uyarlama istegi.

    Ogrenci adi, sinifi, kimligi ve BEP bilgisi yoktur; extra="forbid" bunu zorlar.
    """

    gorev: Literal["uyarlama"]
    soru_metni: Metin
    siklar: Siklar
    ayarlar: LlmAyarlari


class LlmUyarlamaYaniti(_Sema):
    """Bolum 2: LLM'in dondurdugu uyarlama. Cevap veya "dogru" bilgisi kabul edilmez."""

    cumleler: Cumleler


class IslemCikarmaYaniti(_Sema):
    """Bolum 3: LLM'in islem cikarma yaniti (asil ve uyarlanmis metin icin ayri ayri)."""

    islem: str
    soru_hedefi: str
    cozulebilir: StrictBool


# ---------------------------------------------------------------------------
# Ogrenci ayarlari (bolum 4, 9, 11, 12)
# ---------------------------------------------------------------------------


class OgrenciAyarlariYaniti(_Sema):
    """Bolum 4, 9, 11, 12: ogrencinin tam ayar nesnesi (uretim anindaki kopya dahil)."""

    profil: Profil
    max_kelime: MaxKelime
    yazi_tipi: YaziTipi
    punto: Punto
    satir_araligi: float = Field(gt=0)
    renkli_hece: StrictBool
    opendyslexic: StrictBool


class AyarGuncellemeIstegi(_Sema):
    """Bolum 9: `PUT /ogrenciler/{id}/ayarlar` govdesi.

    `profil` ve `satir_araligi` degistirilemez; gonderilirse 422 (extra="forbid").
    """

    max_kelime: MaxKelime
    yazi_tipi: YaziTipi
    punto: Punto
    renkli_hece: StrictBool
    opendyslexic: StrictBool


# ---------------------------------------------------------------------------
# Kagit sonucu ve uyarlanmis kagit (bolum 4, 5, 11)
# ---------------------------------------------------------------------------


class KagitBilgisi(_Sema):
    """Bolum 4 ve 10: kagidin ust bilgisi."""

    id: Kimlik
    baslik: Ad
    sinif: Sinif
    ders: Ders
    kaynak: Kaynak
    durum: KagitDurumu


class SoruYaniti(_Sema):
    """Bolum 4: onaylanmis asil soru; islem ve cevap kodla hesaplanir."""

    id: Kimlik
    sira: int = Field(ge=1)
    asil_metin: Metin
    siklar: Siklar
    asil_islem: str | None
    asil_cevap: str | None


class SayiDenetimi(_Sema):
    """Bolum 4-5: denetim.sayilar."""

    gecti: StrictBool
    asil: list[str]
    yeni: list[str]


class IfadeDenetimi(_Sema):
    """Bolum 4-5: denetim.islem ve denetim.cevap (islem cikarilamazsa null)."""

    gecti: StrictBool
    asil: str | None
    yeni: str | None


class OlumsuzlukKosulDenetimi(_Sema):
    """Bolum 4-5: denetim.olumsuzluk_kosul."""

    gecti: StrictBool
    eksik: list[str]
    fazla: list[str]


class SikDenetimi(_Sema):
    """Bolum 4-5: denetim.siklar."""

    gecti: StrictBool


class CumleUzunluguDenetimi(_Sema):
    """Bolum 4-5: denetim.cumle_uzunlugu."""

    gecti: StrictBool
    sinir: int = Field(ge=1)
    en_uzun: int = Field(ge=0)


class Denetim(_Sema):
    """Bolum 4-5: uyarlanmis sorunun kod denetim sonucu."""

    sayilar: SayiDenetimi
    islem: IfadeDenetimi
    cevap: IfadeDenetimi
    olumsuzluk_kosul: OlumsuzlukKosulDenetimi
    siklar: SikDenetimi
    cumle_uzunlugu: CumleUzunluguDenetimi


class UyarlanmisSoruYaniti(_Sema):
    """Bolum 4-5 ve 11: uyarlanmis soru nesnesi.

    `PATCH /uyarlanmis-sorular/{id}`, `.../yeniden-uret` ve `.../asli-kullan` bunu doner.
    """

    id: Kimlik
    soru_id: Kimlik
    cumleler: Cumleler
    islem: str | None
    cevap: str | None
    denetim: Denetim
    uyari_notu: str | None
    deneme: int = Field(ge=1)
    elle_duzeltildi: StrictBool
    asli_kullanildi: StrictBool
    durum: UyarlanmisSoruDurumu
    gerekce: str | None


class UyarlanmisKagitYaniti(_Sema):
    """Bolum 4: bir ogrenci icin uyarlanmis kagit. Ogrenci adi tasimaz."""

    id: Kimlik
    ogrenci_id: Kimlik
    isaret: OgrenciIsareti
    isaret_no: int = Field(ge=1)
    ayarlar: OgrenciAyarlariYaniti
    durum: UyarlanmisKagitDurumu
    sorular: list[UyarlanmisSoruYaniti]


class Ilerleme(_Sema):
    """Bolum 11: uyarlama surerken ilerleme."""

    tamamlanan: int = Field(ge=0)
    toplam: int = Field(ge=0)

    @model_validator(mode="after")
    def _tamamlanan_toplami_asmaz(self) -> Ilerleme:
        if self.tamamlanan > self.toplam:
            raise ValueError("tamamlanan toplamdan büyük olamaz")
        return self


class UretimBilgisi(_Sema):
    """Bolum 4: uretimde kullanilan LLM saglayicisi ve modeli."""

    saglayici: str
    model: str


class KagitSonucuYaniti(_Sema):
    """Bolum 4 ve 11: `GET /api/v1/kagitlar/{id}` yaniti."""

    surum: Literal["1.0"]
    kagit: KagitBilgisi
    sorular: list[SoruYaniti]
    uyarlanmis_kagitlar: list[UyarlanmisKagitYaniti]
    ilerleme: Ilerleme | None
    uretim: UretimBilgisi


# ---------------------------------------------------------------------------
# Cozulmus kagit ve oneri (bolum 6, 12)
# ---------------------------------------------------------------------------


class AlgilananIsaret(_Sema):
    """Bolum 12: cozum fotografindan algilanan kutu durumu."""

    soru_id: Kimlik
    kutu: Kutu


class CozumIsaretleriYaniti(_Sema):
    """Bolum 12: `POST /uyarlanmis-kagitlar/{id}/cozum` yaniti."""

    uyarlanmis_kagit_id: Kimlik
    sayfa: int = Field(ge=1)
    isaretler: list[AlgilananIsaret]


class DuzeltilmisIsaret(_Sema):
    """Bolum 12: ogretmenin duzeltip dogru/yanlis isaretledigi kutu."""

    soru_id: Kimlik
    kutu: Kutu
    sonuc: CozumSonucu


class OneriIstegi(_Sema):
    """Bolum 12: `POST /uyarlanmis-kagitlar/{id}/cozum/oneri` govdesi."""

    isaretler: Annotated[list[DuzeltilmisIsaret], Field(min_length=1)]


class OneriIsareti(_Sema):
    """Bolum 6: oneri yanitindaki isaret; en uzun cumlenin kelime sayisi eklenir."""

    soru_id: Kimlik
    kutu: Kutu
    sonuc: CozumSonucu
    en_uzun_cumle: int = Field(ge=0)


class AyarOnerisi(_Sema):
    """Bolum 6: kural tablosunun onerdigi ayar degisikligi."""

    ayar: Literal["max_kelime"]
    simdiki: MaxKelime
    onerilen: MaxKelime
    gerekce: Metin


class OneriYaniti(_Sema):
    """Bolum 6 ve 12: ayar onerisi yaniti.

    Oneri yoksa `oneri` null olur ve `mesaj` nedeni yazar. Belgedeki ornek `mesaj`
    tasimadigi icin, `mesaj` bos oldugunda yanitta hic yer almaz.
    """

    uyarlanmis_kagit_id: Kimlik
    isaretler: list[OneriIsareti]
    oneri: AyarOnerisi | None
    durum: Literal["ogretmen_onayi_bekliyor", "oneri_yok"]
    mesaj: str | None = None

    @model_validator(mode="after")
    def _oneri_yoksa_mesaj_var(self) -> OneriYaniti:
        if self.oneri is None and not self.mesaj:
            raise ValueError("öneri yoksa mesaj nedeni yazmalı")
        if (self.oneri is None) != (self.durum == "oneri_yok"):
            raise ValueError("durum ile öneri uyuşmuyor")
        return self

    @model_serializer(mode="wrap")
    def _bos_mesaji_atla(self, isleyici: Any) -> dict[str, Any]:
        veri = isleyici(self)
        if veri.get("mesaj") is None:
            veri.pop("mesaj", None)
        return veri


class OneriKarariIstegi(_Sema):
    """Bolum 12: `POST /uyarlanmis-kagitlar/{id}/cozum/oneri/karar` govdesi."""

    kabul: StrictBool


class OneriKarariYaniti(_Sema):
    """Bolum 12: karar sonrasi ogrencinin guncel ayarlari."""

    durum: Literal["kabul_edildi", "reddedildi"]
    ayarlar: OgrenciAyarlariYaniti


# ---------------------------------------------------------------------------
# Hesap (bolum 8)
# ---------------------------------------------------------------------------

_EPOSTA_DESENI = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _epostayi_duzenle(deger: str) -> str:
    return deger.strip().lower()


class KayitIstegi(_Sema):
    """Bolum 8: `POST /hesap/kayit` govdesi."""

    ad: Ad
    eposta: Annotated[str, StringConstraints(max_length=254)]
    parola: Annotated[str, StringConstraints(min_length=8, max_length=256)]

    @field_validator("eposta")
    @classmethod
    def _eposta_bicimi(cls, deger: str) -> str:
        deger = _epostayi_duzenle(deger)
        if not _EPOSTA_DESENI.fullmatch(deger):
            raise ValueError("geçerli bir e-posta adresi girin")
        return deger


class GirisIstegi(_Sema):
    """Bolum 8: `POST /hesap/giris` govdesi. Bicim hatasi yerine yanlis giris 401 doner."""

    eposta: Annotated[str, StringConstraints(min_length=1, max_length=254)]
    parola: Annotated[str, StringConstraints(min_length=1, max_length=256)]

    @field_validator("eposta")
    @classmethod
    def _eposta_duzenle(cls, deger: str) -> str:
        return _epostayi_duzenle(deger)


class OgretmenYaniti(_Sema):
    """Bolum 8: kayit, giris ve `GET /hesap/ben` yaniti."""

    id: Kimlik
    ad: str
    eposta: str


# ---------------------------------------------------------------------------
# Ogrenciler (bolum 9)
# ---------------------------------------------------------------------------


class BepYaniti(_Sema):
    """Bolum 9: BEP belgesi ust bilgisi (`POST /ogrenciler/{id}/bep` yaniti da budur)."""

    dosya_adi: str
    boyut: int = Field(ge=0)
    yukleme: AwareDatetime


class OgrenciYaniti(_Sema):
    """Bolum 9: ogrenci nesnesi. Tani alani yoktur."""

    id: Kimlik
    ad: str
    sinif: Sinif
    ayarlar: OgrenciAyarlariYaniti
    bep: BepYaniti | None


class OgrenciListesiYaniti(_Sema):
    """Bolum 9: `GET /ogrenciler` yaniti."""

    ogrenciler: list[OgrenciYaniti]


class OgrenciOlusturmaIstegi(_Sema):
    """Bolum 9: `POST /ogrenciler` govdesi."""

    ad: Ad
    sinif: Sinif


class OgrenciGuncellemeIstegi(_Sema):
    """Bolum 9: `PATCH /ogrenciler/{id}` govdesi; yalnizca degisen alanlar gelir."""

    ad: Ad | None = None
    sinif: Sinif | None = None

    @field_validator("ad", "sinif", mode="before")
    @classmethod
    def _null_gonderilemez(cls, deger: Any) -> Any:
        if deger is None:
            raise ValueError("alan boş gönderilemez")
        return deger


# ---------------------------------------------------------------------------
# Kagit girisi (bolum 10)
# ---------------------------------------------------------------------------


class KagitOzeti(_Sema):
    """Bolum 10: kagit listesindeki bir kagit."""

    id: Kimlik
    baslik: str
    sinif: Sinif
    ders: Ders
    kaynak: Kaynak
    durum: KagitDurumu
    soru_sayisi: int = Field(ge=0)
    ogrenci_sayisi: int = Field(ge=0)
    olusturma: AwareDatetime


class KagitListesiYaniti(_Sema):
    """Bolum 10: `GET /kagitlar` yaniti, yeniden eskiye."""

    kagitlar: list[KagitOzeti]


class OkunanSoru(_Sema):
    """Bolum 10: metin onayi icin okunan soru. `elle_kontrol` kaydedilmez."""

    id: Kimlik
    sira: int = Field(ge=1)
    asil_metin: str
    siklar: Siklar
    elle_kontrol: StrictBool


class KagitOlusturmaYaniti(_Sema):
    """Bolum 10: `POST /kagitlar` (201) ve `PUT /kagitlar/{id}/sorular` yaniti."""

    kagit: KagitBilgisi
    sorular: list[OkunanSoru]


class OnaylananSoru(_Sema):
    """Bolum 10: metin onayindaki bir soru; yeni soruda `id` null."""

    id: Kimlik | None
    asil_metin: Metin
    siklar: Siklar


class SoruOnayIstegi(_Sema):
    """Bolum 10: `PUT /kagitlar/{id}/sorular` govdesi. Sira listedeki siradir."""

    sorular: Annotated[list[OnaylananSoru], Field(min_length=1)]


# ---------------------------------------------------------------------------
# Uyarlama ve onay (bolum 11)
# ---------------------------------------------------------------------------


class UyarlaIstegi(_Sema):
    """Bolum 11: `POST /kagitlar/{id}/uyarla` govdesi."""

    ogrenci_idleri: Annotated[list[Kimlik], Field(min_length=1)]

    @field_validator("ogrenci_idleri")
    @classmethod
    def _tekrar_yok(cls, deger: list[str]) -> list[str]:
        if len(set(deger)) != len(deger):
            raise ValueError("aynı öğrenci iki kez seçilemez")
        return deger


class UyarlaYaniti(_Sema):
    """Bolum 11: uyarla istegine 202 yaniti; is arka planda surer."""

    kagit_id: Kimlik
    durum: Literal["uyarlaniyor"]


class ElleDuzeltmeIstegi(_Sema):
    """Bolum 11: `PATCH /uyarlanmis-sorular/{id}` govdesi."""

    cumleler: Cumleler


class OnayYaniti(_Sema):
    """Bolum 11: `POST /uyarlanmis-kagitlar/{id}/onay` yaniti."""

    id: Kimlik
    durum: Literal["onaylandi"]
    onay_zamani: AwareDatetime


class BaskiKagidi(_Sema):
    """Bolum 11: baski yanitindaki kagit ust bilgisi."""

    id: Kimlik
    baslik: str
    sinif: Sinif


class BaskiSorusu(_Sema):
    """Bolum 11: baskida tek soru."""

    sira: int = Field(ge=1)
    cumleler: Cumleler
    siklar: Siklar


class BaskiYaniti(_Sema):
    """Bolum 11: `GET /uyarlanmis-kagitlar/{id}/baski` yaniti. Ogrenci adi bulunmaz."""

    kagit: BaskiKagidi
    isaret: OgrenciIsareti
    isaret_no: int = Field(ge=1)
    ayarlar: OgrenciAyarlariYaniti
    sorular: list[BaskiSorusu]


# ---------------------------------------------------------------------------
# Disari giden veri (bolum 13)
# ---------------------------------------------------------------------------


class ApiKaydiYaniti(_Sema):
    """Bolum 13: dis API'ye giden bir cagrinin kaydi. Ogrenci kimligi tasimaz."""

    zaman: AwareDatetime
    amac: ApiAmaci
    giden_metin: str
    giden_bayt: int = Field(ge=0)
    model: str


class GidenVeriYaniti(_Sema):
    """Bolum 13: `GET /giden-veri` yaniti, ogretmenin son 100 cagrisi."""

    toplam_bayt: int = Field(ge=0)
    kayitlar: list[ApiKaydiYaniti]
