# Empaquetado autocontenido (cap. 4, 4.3.5.2). ADR-0008.
# Python 3.12: mthree 3.0.0 publica ruedas hasta cp312.
FROM python:3.12-slim

LABEL org.opencontainers.image.title="hq-devops" \
      org.opencontainers.image.description="API y panel de la aplicación híbrida QAOA/MaxCut (trabajo final TAIS)" \
      org.opencontainers.image.source="https://github.com/pcontreras4/HQ-DevOps-Trabajo-Final-TAIS"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HQ_EVIDENCIAS=/app/evidencias

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY hqdevops/ hqdevops/
COPY api/ api/
COPY panel/ panel/
COPY data/ data/
COPY config/ config/
COPY baselines/ baselines/
COPY evidencias/ evidencias/

# Sin privilegios de root en tiempo de ejecución.
RUN useradd --create-home --uid 10001 app && chown -R app /app/evidencias
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/salud', timeout=4)"
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
