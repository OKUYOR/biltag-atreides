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


BELGEDEKI_HATA_KODLARI: dict[int, tuple[str, ...]] = {
    401: ("GIRIS_GEREKLI", "GIRIS_HATALI"),
    404: ("BULUNAMADI",),
    409: (
        "METIN_ONAYSIZ",
        "UYARLANIYOR",
        "DURDURULMUS_SORU_VAR",
        "KAGIT_ONAYSIZ",
        "WORD_DEGIL",
        "EPOSTA_KAYITLI",
    ),
    410: ("OZGUN_SILINDI",),
    413: ("DOSYA_BUYUK",),
    415: ("DOSYA_TURU",),
    422: ("GECERSIZ_ALAN", "OKUNAMADI", "SORU_BULUNAMADI"),
    429: ("COK_SIK",),
    502: ("LLM_ULASILAMADI", "SUNUCU_ULASILAMADI"),
}
"""Bolum 7 tablosundaki ornek kodlar, duruma gore. Tablo ornektir, kapali liste
degildir; `HataIcerigi.kod` bu yuzden serbest metindir. Testler tabloyla esitligi
denetler, boylece belgeye eklenen kod burada da gorunur."""


# ---------------------------------------------------------------------------
# Ortak tipler
# ---------------------------------------------------------------------------

Kimlik = Annotated[str, StringConstraints(min_length=1, max_length=64)]
"""Kayit kimligi (veritabaninda uuid4 metni; belgedeki orneklerde okunur adlar)."""

Metin = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Ad = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Sinif = Annotated[int, Field(ge=1, le=12)]
Siklar = list[Metin] | None
Konum = Annotated[float, Field(ge=0, allow_inf_nan=False)]
"""Sayfa uzerinde milimetre; baslangic sol ust kosedir (bolum 4)."""
Olcu = Annotated[float, Field(gt=0, allow_inf_nan=False)]
"""Genislik veya yukseklik, milimetre (bolum 4)."""
Cumleler = Annotated[list[Metin], Field(min_length=1)]

MaxKelime = Literal[4, 6, 8, 10, 12]
YaziTipi = Literal["arial", "verdana"]
Punto = Literal[14, 16, 18]
Profil = Literal["okuma_destegi"]
Ders = Literal["matematik"]
Kaynak = Literal["fotograf", "docx", "pdf"]
KagitDurumu = Literal["metin_onayi", "metin_onaylandi", "uyarlaniyor", "hazir"]
UyarlanmisKagitDurumu = Literal["onaya_hazir", "durduruldu", "onaylandi"]
UyarlanmisSoruDurumu = Literal["gecti", "durduruldu"]
CozumSonucu = Literal["dogru", "yanlis", "bos"]
ApiAmaci = Literal["uyarlama", "islem_cikarma", "uyari"]
OgrenciIsareti = Literal["\u25a1"]  # □ ; sinif icin cikti uretilmez (ozgun kagit kullanilir)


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
    # Sonradan eklendi: eski kâğıtların ayar kopyasında yoktur.
    harf_araligi: StrictBool = False
    kalin_sayilar: StrictBool = False
    cumle_boslugu: StrictBool = False


class AyarGuncellemeIstegi(_Sema):
    """Bolum 9: `PUT /ogrenciler/{id}/ayarlar` govdesi.

    `profil` degistirilemez; gonderilirse 422 (extra="forbid").
    `satir_araligi` 1.5 veya 2'dir (NFR-05: 1.5'in altina inmez); verilmezse kayitli deger kalir.
    """

    max_kelime: MaxKelime
    yazi_tipi: YaziTipi
    punto: Punto
    satir_araligi: float | None = None
    harf_araligi: StrictBool | None = None
    kalin_sayilar: StrictBool | None = None
    cumle_boslugu: StrictBool | None = None
    renkli_hece: StrictBool
    opendyslexic: StrictBool

    @field_validator("satir_araligi")
    @classmethod
    def _satir_araligi(cls, deger: float | None) -> float | None:
        if deger not in (None, 1.5, 2.0):
            raise ValueError("Satır aralığı 1,5 veya 2 olabilir.")
        return deger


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
    ozgun_silinme: AwareDatetime | None
    """Ozgun dosyanin silinecegi (veya silindigi) an; ozgun yoksa null."""


class KoruParcasi(_Sema):
    """Bolum 4: `gorsel` icinden kesilip aynen basilan parca (baslik, resim, sik...)."""

    id: Kimlik
    tur: Literal["koru"]
    x_mm: Konum
    y_mm: Konum
    genislik_mm: Olcu
    yukseklik_mm: Olcu
    sabit: StrictBool


class SoruParcasi(_Sema):
    """Bolum 4: yerine `etiket` ve yeni cumleler yazilan soru metni parcasi."""

    id: Kimlik
    tur: Literal["soru"]
    soru_id: Kimlik
    x_mm: Konum
    y_mm: Konum
    genislik_mm: Olcu
    yukseklik_mm: Olcu
    ozgun_punto: Olcu
    sabit: StrictBool


Parca = Annotated[KoruParcasi | SoruParcasi, Field(discriminator="tur")]


class Sayfa(_Sema):
    """Bolum 4 ve 10: temizlenmis sayfa ve parcalari."""

    no: int = Field(ge=1)
    genislik_mm: Olcu
    yukseklik_mm: Olcu
    gorsel: Metin
    parcalar: list[Parca]

    @field_validator("parcalar")
    @classmethod
    def _parca_kimligi_tekil(cls, deger: list[Any]) -> list[Any]:
        kimlikler = [parca.id for parca in deger]
        if len(set(kimlikler)) != len(kimlikler):
            raise ValueError("aynı sayfada iki parça aynı kimliği taşıyamaz")
        return deger


Sayfalar = list[Sayfa] | None
"""Word kaynakli kagitta veya ozgun dosya silindikten sonra null (bolum 4)."""


class SoruYaniti(_Sema):
    """Bolum 4: onaylanmis asil soru; islem ve cevap kodla hesaplanir.

    `atla` true olan soru degismez: `asil_islem` ve `asil_cevap` null olur.
    """

    id: Kimlik
    sira: int = Field(ge=1)
    asil_metin: Metin
    siklar: Siklar
    etiket: str
    atla: StrictBool
    asil_islem: str | None
    asil_cevap: str | None

    @model_validator(mode="after")
    def _atlanan_soru_hesaplanmaz(self) -> SoruYaniti:
        if self.atla and (self.asil_islem is not None or self.asil_cevap is not None):
            raise ValueError("atlanan soruda işlem ve cevap boş olmalı")
        return self


class SayiDenetimi(_Sema):
    """Bolum 4-5: denetim.sayilar."""

    gecti: StrictBool
    asil: list[str]
    yeni: list[str]


class IfadeDenetimi(_Sema):
    """Bolum 4-5: denetim.islem ve denetim.cevap (islem cikarilamazsa null).

    `hesaplanmadi`: cevap gorsele bagli, karsilastirma yapilmadi (#58). O zaman `gecti`
    "dogru" demek degildir; asil ve yeni null'dir.
    """

    gecti: StrictBool
    asil: str | None
    yeni: str | None
    hesaplanmadi: StrictBool = Field(default=False, exclude_if=lambda v: not v)


class GondermeDenetimi(_Sema):
    """Bolum 4-5: denetim.gonderme, yalnizca cevabi hesaplanamayan soruda (#58).

    Asil metindeki gorsel gonderme sozleri (`eksik`: yenide olmayanlar) ve oncul numaralari.
    """

    gecti: StrictBool
    eksik: list[str]
    asil_oncul: list[str]
    yeni_oncul: list[str]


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
    gonderme: GondermeDenetimi | None = Field(default=None, exclude_if=lambda v: v is None)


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
    sayfalar: Sayfalar
    sorular: list[SoruYaniti]
    uyarlanmis_kagitlar: list[UyarlanmisKagitYaniti]
    ilerleme: Ilerleme | None
    uretim: UretimBilgisi


# ---------------------------------------------------------------------------
# Isaretler ve ayar onerisi (bolum 6, 12)
# ---------------------------------------------------------------------------


class OgretmenIsareti(_Sema):
    """Bolum 12: ogretmenin bir soru icin verdigi dogru/yanlis/bos isareti."""

    soru_id: Kimlik
    sonuc: CozumSonucu


class OneriIstegi(_Sema):
    """Bolum 12: `POST /uyarlanmis-kagitlar/{id}/cozum/oneri` govdesi.

    Her uyarlanmis sorunun isaretli olmasini servis denetler (eksikse 422).
    """

    isaretler: Annotated[list[OgretmenIsareti], Field(min_length=1)]

    @field_validator("isaretler")
    @classmethod
    def _soru_tekrar_etmez(cls, deger: list[OgretmenIsareti]) -> list[OgretmenIsareti]:
        kimlikler = [isaret.soru_id for isaret in deger]
        if len(set(kimlikler)) != len(kimlikler):
            raise ValueError("aynı soru iki kez işaretlenemez")
        return deger


class OneriIsareti(_Sema):
    """Bolum 6: oneri yanitindaki isaret; en uzun cumlenin kelime sayisi eklenir."""

    soru_id: Kimlik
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

    Oneri yoksa `oneri` null olur ve `mesaj` nedeni yazar. Belge `durum` icin
    yalnizca `ogretmen_onayi_bekliyor` degerini tanimlar.
    """

    uyarlanmis_kagit_id: Kimlik
    isaretler: list[OneriIsareti]
    oneri: AyarOnerisi | None
    mesaj: str | None
    durum: Literal["ogretmen_onayi_bekliyor"]

    @model_validator(mode="after")
    def _oneri_yoksa_mesaj_var(self) -> OneriYaniti:
        if self.oneri is None and not (self.mesaj and self.mesaj.strip()):
            raise ValueError("öneri yoksa mesaj nedeni yazmalı")
        return self


class OneriKarariIstegi(_Sema):
    """Bolum 12: `POST /uyarlanmis-kagitlar/{id}/cozum/oneri/karar` govdesi."""

    kabul: StrictBool


class OneriKarariYaniti(_Sema):
    """Bolum 12: karar sonrasi ogrencinin guncel ayarlari.

    Belgedeki ornek yalnizca `kabul_edildi` gosterir; ret de 200 ile ayni bicimde
    doner (bolum 12, docs/03 "Oneriyi kabul / reddet"), `reddedildi` onun karsiligidir.
    """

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
    """Bolum 10: metin onayi icin okunan soru. `elle_kontrol` kaydedilmez.

    Guvenilir okunamayan soruda `elle_kontrol` true olur ve `atla` true baslar.
    `cevap_hesaplanamaz` kaydedilmez; her yanitta soru metninden hesaplanir
    (`girdi.sorular.cevap_hesaplanamaz_mi`). Kagidi durdurmaz, soruyu atlamaz.
    """

    id: Kimlik
    sira: int = Field(ge=1)
    etiket: str
    asil_metin: str
    siklar: Siklar
    atla: StrictBool
    elle_kontrol: StrictBool
    cevap_hesaplanamaz: StrictBool


class KagitOlusturmaYaniti(_Sema):
    """Bolum 10: `POST /kagitlar` (201) ve `PUT /kagitlar/{id}/sorular` yaniti."""

    kagit: KagitBilgisi
    sayfalar: Sayfalar
    sorular: list[OkunanSoru]


class OnaylananSoru(_Sema):
    """Bolum 10: metin onayindaki bir soru. Yalnizca `asil_metin` ve `atla` degisir."""

    id: Kimlik
    asil_metin: Metin
    atla: StrictBool


class SoruOnayIstegi(_Sema):
    """Bolum 10: `PUT /kagitlar/{id}/sorular` govdesi.

    Butun sorular gelir; soru eklenip cikarilamaz. Eksik veya fazla `id` icin 422'yi
    servis verir (kagidin sorularini bilen odur); burada yalnizca tekrar reddedilir.
    """

    sorular: Annotated[list[OnaylananSoru], Field(min_length=1)]

    @field_validator("sorular")
    @classmethod
    def _id_tekrar_etmez(cls, deger: list[OnaylananSoru]) -> list[OnaylananSoru]:
        kimlikler = [soru.id for soru in deger]
        if len(set(kimlikler)) != len(kimlikler):
            raise ValueError("aynı soru iki kez gönderilemez")
        return deger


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
    """Bolum 11: baskida tek soru. Kagittaki butun sorular listelenir.

    `degisti` false ise (`atla` veya asil soru kullanildi) soru ozgun goruntusuyle
    basilir ve `cumleler` null olur; true ise yeni cumleler doludur.
    """

    soru_id: Kimlik
    sira: int = Field(ge=1)
    etiket: str
    degisti: StrictBool
    cumleler: Cumleler | None

    @model_validator(mode="after")
    def _cumleler_degisiklige_uyar(self) -> BaskiSorusu:
        if self.degisti != (self.cumleler is not None):
            raise ValueError("cumleler yalnızca değişen soruda dolu olur")
        return self


class BaskiYaniti(_Sema):
    """Bolum 11: `GET /uyarlanmis-kagitlar/{id}/baski` yaniti. Ogrenci adi bulunmaz.

    Parcalar `GET /kagitlar/{id}` yanitindan alinir; burada tekrarlanmaz.
    """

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
