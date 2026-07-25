release: python manage.py migrate --noinput
web: gunicorn ecommerce_store.wsgi:application --log-file -
