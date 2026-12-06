FROM python:3.15-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dépendances d'abord (couche mise en cache tant que requirements.txt ne change pas)
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Le modèle est produit pendant la construction par la chaîne reproductible :
# même md5, mêmes graines -> même modèle que en local et en CI ; l'image refuse
# de se construire si la porte de qualité est fermée.
RUN ./run.sh

# Bonus : le service ne tourne pas en root
RUN useradd --create-home --uid 1000 velocite && chown -R velocite /app
USER velocite

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
