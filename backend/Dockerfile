# BEP-Köprü arka ucu: FastAPI + PaddleOCR. OCR modeli imaj KURULURKEN iner; ilk çalışmada
# indirme olmaz, kurulumdan sonra internet gerekmez (NFR-03).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# libgomp1: Paddle'ın OpenMP çalışma zamanı. libglib2.0-0 ve libgl1: OpenCV (PaddleOCR
# bağımlılıkları "headless" olmayan sürümünü getirir).
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /uygulama

# 1) Bağımlılıklar: yalnızca paket tanımı ve boş bir paketle kurulur. Paddle sürümleri, OCR'ın
#    denendiği sürümlere sabitlenmiştir (oneDNN uyumsuzluğu için ocr.py'ye bakın). Kaynak kod değişince bu
#    ağır katman (Paddle) yeniden kurulmaz.
COPY pyproject.toml ./
RUN mkdir app && touch app/__init__.py \
    && pip install ".[ocr]" "paddlepaddle==3.3.1" "paddleocr==3.8.0" \
    && pip uninstall -y bep-kopru-backend \
    && rm -rf app

# 2) Uygulama kodu (testler, yerel veri ve .env girmez).
COPY app ./app
RUN pip install --no-deps .

# 3) OCR modelleri imaj kurulurken indirilir ve imajın içinde kalır. Önbellek klasörü sabitlenir:
#    çalışma zamanında aynı klasör kullanılır, bu yüzden yeniden indirme olmaz.
ENV PADDLE_PDX_CACHE_HOME=/modeller
RUN mkdir -p /modeller /veri \
    && python -c "from app.girdi import ocr; ad = ocr.yuklu_tanima_modeli(); print('OCR modeli yuklendi:', ad); assert ad == ocr.TANIMA_MODELI" \
    && useradd --create-home --uid 1000 bep \
    && chown -R bep:bep /modeller /veri

# SQLite veritabanı ve şifreli BEP dosyaları kalıcı volume'da durur.
ENV VERI_KLASORU=/veri
VOLUME /veri

USER bep
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
