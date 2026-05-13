FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Все наши зависимости (aiogram, asyncpg, pydantic) поставляются готовыми
# wheel-ами под linux/amd64 и linux/arm64, поэтому apt-get / gcc не нужны.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot ./bot

RUN mkdir -p /app/logs && \
    useradd --create-home --uid 1000 botuser && \
    chown -R botuser:botuser /app
USER botuser

CMD ["python", "-m", "bot.main"]
