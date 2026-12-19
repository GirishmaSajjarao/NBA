FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m nextgen
COPY --chown=nextgen . .
RUN mkdir -p /app/storage && chown nextgen /app/storage
USER nextgen
EXPOSE 8501
HEALTHCHECK CMD python -c "import os,urllib.request; urllib.request.urlopen('http://localhost:10000/healthz' if os.getenv('RENDER_EXTERNAL_HOSTNAME') else 'http://localhost:8501/_stcore/health')"
CMD if [ -n "$RENDER_EXTERNAL_HOSTNAME" ]; then exec uvicorn api:app --host 0.0.0.0 --port 10000 --workers 1; else exec streamlit run app.py --server.address=0.0.0.0; fi
