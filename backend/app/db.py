"""Veritabanı bağlantısı (SQLAlchemy 2.x, SQLite)."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session


class Taban(DeclarativeBase):
    pass


def _yabanci_anahtarlari_ac(dbapi_baglantisi, _baglanti_kaydi) -> None:
    imlec = dbapi_baglantisi.cursor()
    try:
        imlec.execute("PRAGMA foreign_keys=ON")
    finally:
        imlec.close()


def motor_olustur(veritabani_url: str) -> Engine:
    """Motoru kurar; her yeni bağlantıda SQLite yabancı anahtar denetimi açılır."""
    baglanti_secenekleri: dict = {}
    if veritabani_url.startswith("sqlite"):
        # FastAPI istekleri farklı iş parçacıklarında çalışabilir.
        baglanti_secenekleri["check_same_thread"] = False
    motor = create_engine(veritabani_url, connect_args=baglanti_secenekleri)
    if motor.dialect.name == "sqlite":
        event.listen(motor, "connect", _yabanci_anahtarlari_ac)
    return motor


def tablolari_olustur(motor: Engine) -> None:
    # Modeller Taban.metadata'ya kaydolsun diye içe aktarılır.
    import app.modeller  # noqa: F401

    Taban.metadata.create_all(motor)


def db_oturumu(request: Request) -> Iterator[Session]:
    """FastAPI bağımlılığı: istek başına bir oturum açar ve kapatır."""
    oturum: Session = request.app.state.oturum_fabrikasi()
    try:
        yield oturum
    finally:
        oturum.close()
