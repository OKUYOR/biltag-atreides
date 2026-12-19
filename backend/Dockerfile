# BEP-Köprü arka ucu. OCR'sız temel imaj; PaddleOCR'ı #12 ekler.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /uygulama

# Yalnızca paket tanımı ve kaynak kopyalanır (testler, yerel veri ve .env girmez).
COPY pyproject.toml ./
COPY app ./app
RUN pip install . \
    && useradd --create-home --uid 1000 bep \
    && mkdir -p /veri \
    && chown bep:bep /veri

# SQLite veritabanı ve şifreli BEP dosyaları kalıcı volume'da durur.
ENV VERI_KLASORU=/veri
VOLUME /veri

USER bep
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
