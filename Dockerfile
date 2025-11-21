FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

RUN adduser --disabled-password --no-create-home simrs && chown -R simrs:simrs /app && chmod +x /app/entrypoint.sh
USER simrs

ENV DJANGO_SETTINGS_MODULE=simrs_backend.settings

ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "simrs_backend.wsgi:application", "--bind", "0.0.0.0:8000"]

