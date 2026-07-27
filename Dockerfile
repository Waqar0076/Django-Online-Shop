FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Hugging Face Spaces containers run as a non-root UID 1000 user.
# /app is chowned so that user can create db.sqlite3, media/, and
# staticfiles/ at runtime.
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 7860

# collectstatic and migrate run at container start, not build time:
# HF Spaces only exposes secrets (DJANGO_SECRET_KEY, etc.) to the
# running container, not to the docker build step. seed_data is
# idempotent and safe to re-run on every start (needed since the free
# tier's disk resets on rebuild/restart anyway).
CMD ["sh", "-c", "python manage.py collectstatic --noinput && python manage.py migrate --noinput && python manage.py seed_data && exec gunicorn ecommerce_store.wsgi:application --bind 0.0.0.0:7860 --workers 2 --threads 2 --timeout 60"]
