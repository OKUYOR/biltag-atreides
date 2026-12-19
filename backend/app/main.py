"""FastAPI uygulama fabrikası.

Router'lar ``app/routers/`` altından kendiliğinden bulunur; yeni bir router
eklemek için bu dosyaya dokunulmaz.
"""

from __future__ import annotations

import importlib
import logging
import pkgutil

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

import app.routers as router_paketi
from app.ayarlar import Ayarlar, ayarlari_oku
from app.db import motor_olustur, tablolari_olustur
from app.semalar import ApiHatasi

API_ONEKI = "/api/v1"

gunluk = logging.getLogger(__name__)

# HTTP durum kodu -> (hata kodu, sade Türkçe mesaj)
_HTTP_HATALARI: dict[int, tuple[str, str]] = {
    400: ("GECERSIZ_ISTEK", "İstek anlaşılamadı."),
    401: ("GIRIS_GEREKLI", "Bu işlem için giriş yapmalısınız."),
    403: ("ERISIM_YOK", "Bu işlem için izniniz yok."),
    404: ("BULUNAMADI", "Aradığınız kayıt bulunamadı."),
    405: ("YONTEM_GECERSIZ", "Bu adres bu yöntemle kullanılamaz."),
    409: ("CAKISMA", "Bu işlem şu anda yapılamaz."),
    410: ("OZGUN_SILINDI", "Özgün dosyanın saklama süresi dolduğu için silindi. Kâğıdı yeniden yükleyin."),
    413: ("DOSYA_BUYUK", "Dosya çok büyük."),
    415: ("DOSYA_TURU", "Dosya türü desteklenmiyor."),
    422: ("GECERSIZ_ALAN", "Gönderilen bilgilerde geçersiz alan var."),
    429: ("COK_SIK", "Çok sık deneme yapıldı. Biraz bekleyip yeniden deneyin."),
}
_SUNUCU_HATASI = ("SUNUCU_HATASI", "Beklenmeyen bir hata oluştu. Lütfen yeniden deneyin.")


def hata_yaniti(durum: int, kod: str, mesaj: str, basliklar: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=durum,
        content={"hata": {"kod": kod, "mesaj": mesaj}},
        headers=basliklar,
    )


def _dogrulama_mesaji(hata: RequestValidationError) -> str:
    alanlar: list[str] = []
    for ayrinti in hata.errors():
        if ayrinti.get("type") == "json_invalid":
            # Konum bir alan adı değil, JSON metnindeki karakter sırasıdır.
            return "Gönderilen bilgiler okunamadı. Biçimi kontrol edin."
        konum = [str(p) for p in ayrinti.get("loc", ()) if p not in ("body", "query", "path", "header", "cookie")]
        ad = ".".join(konum)
        if ad and ad not in alanlar:
            alanlar.append(ad)
    if alanlar:
        return "Gönderilen bilgilerde geçersiz alan var: " + ", ".join(alanlar) + "."
    return "Gönderilen bilgilerde geçersiz alan var."


def _beklenmeyen_hatayi_logla(istek_yontemi: str, yol: str, hata: Exception) -> None:
    # Logda yalnızca yol ve hata türü durur; hata metni ve traceback parola,
    # jeton veya öğrenci bilgisi taşıyabilir.
    gunluk.error("Beklenmeyen hata: %s %s -> %s", istek_yontemi, yol, type(hata).__name__)


class _BeklenmeyenHataAraKatmani:
    """Beklenmeyen hatayı 500 ``SUNUCU_HATASI`` yanıtına çevirir ve yutar.

    Starlette'in ``Exception`` yakalayıcısı yanıtı gönderdikten sonra hatayı
    yeniden fırlatır; uvicorn da hata metniyle birlikte tam traceback'i loglar.
    Bu ara katman hatayı sunucuya ulaşmadan durdurur.
    """

    def __init__(self, uygulama: ASGIApp) -> None:
        self.uygulama = uygulama

    async def __call__(self, kapsam: Scope, al: Receive, gonder: Send) -> None:
        if kapsam["type"] != "http":
            await self.uygulama(kapsam, al, gonder)
            return

        yanit_basladi = False

        async def _gonder(mesaj: Message) -> None:
            nonlocal yanit_basladi
            if mesaj["type"] == "http.response.start":
                yanit_basladi = True
            await gonder(mesaj)

        try:
            await self.uygulama(kapsam, al, _gonder)
        except Exception as hata:
            _beklenmeyen_hatayi_logla(kapsam.get("method", ""), kapsam.get("path", ""), hata)
            if not yanit_basladi:
                await hata_yaniti(500, *_SUNUCU_HATASI)(kapsam, al, gonder)


def hata_yakalayicilari_ekle(uygulama: FastAPI) -> None:
    @uygulama.exception_handler(ApiHatasi)
    async def _api_hatasi(_istek: Request, hata: ApiHatasi) -> JSONResponse:
        return hata_yaniti(hata.durum, hata.kod, hata.mesaj)

    @uygulama.exception_handler(StarletteHTTPException)
    async def _http_hatasi(_istek: Request, hata: StarletteHTTPException) -> JSONResponse:
        # Çerçevenin İngilizce ayrıntısı (detail) yerine sabit Türkçe mesaj döner.
        if hata.status_code >= 500:
            kod, mesaj = _SUNUCU_HATASI
        else:
            kod, mesaj = _HTTP_HATALARI.get(hata.status_code, ("ISTEK_HATASI", "İstek işlenemedi."))
        return hata_yaniti(hata.status_code, kod, mesaj, getattr(hata, "headers", None))

    @uygulama.exception_handler(RequestValidationError)
    async def _dogrulama_hatasi(_istek: Request, hata: RequestValidationError) -> JSONResponse:
        # Gönderilen değerler (parola olabilir) yanıta ve loga yazılmaz; yalnızca alan adları.
        return hata_yaniti(422, "GECERSIZ_ALAN", _dogrulama_mesaji(hata))

    @uygulama.exception_handler(Exception)
    async def _beklenmeyen_hata(istek: Request, hata: Exception) -> JSONResponse:
        # Yedek: asıl işi _BeklenmeyenHataAraKatmani yapar. Ayrıntı yanıta sızmaz.
        _beklenmeyen_hatayi_logla(istek.method, istek.url.path, hata)
        return hata_yaniti(500, *_SUNUCU_HATASI)


def routerlari_bul(uygulama: FastAPI) -> list[str]:
    """``app.routers`` paketindeki ``router`` tanımlayan her modülü ekler.

    Eklenen modül adlarını döner.
    """
    eklenenler: list[str] = []
    for modul_bilgisi in sorted(pkgutil.iter_modules(router_paketi.__path__), key=lambda m: m.name):
        if modul_bilgisi.name.startswith("_"):
            continue
        modul = importlib.import_module(f"{router_paketi.__name__}.{modul_bilgisi.name}")
        router = getattr(modul, "router", None)
        if isinstance(router, APIRouter):
            uygulama.include_router(router, prefix=API_ONEKI)
            eklenenler.append(modul_bilgisi.name)
    return eklenenler


def uygulama_olustur(ayarlar: Ayarlar | None = None) -> FastAPI:
    ayarlar = ayarlar if ayarlar is not None else ayarlari_oku()

    ayarlar.veri_klasoru.mkdir(parents=True, exist_ok=True)
    motor = motor_olustur(ayarlar.veritabani_url)
    tablolari_olustur(motor)

    uygulama = FastAPI(title="BEP-Köprü", version="0.1.0")
    uygulama.state.ayarlar = ayarlar
    uygulama.state.motor = motor
    uygulama.state.oturum_fabrikasi = sessionmaker(bind=motor, expire_on_commit=False)

    hata_yakalayicilari_ekle(uygulama)
    uygulama.add_middleware(_BeklenmeyenHataAraKatmani)

    @uygulama.get("/healthz", include_in_schema=False)
    def saglik() -> dict[str, str]:
        return {"durum": "ok"}

    routerlari_bul(uygulama)
    return uygulama


app = uygulama_olustur()
