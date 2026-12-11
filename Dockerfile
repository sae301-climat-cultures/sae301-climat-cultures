# Image de l'application web FLORA2050 (Flask).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FLASK_ENV=production
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY wsgi.py .
COPY app ./app

RUN useradd --system --uid 10001 flora
USER flora

EXPOSE 8100
CMD ["gunicorn", "--bind", "0.0.0.0:8100", "--workers", "2", "wsgi:application"]
