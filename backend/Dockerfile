FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/data/huggingface
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./requirements.txt
# RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 \
#     && pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir --default-timeout=1000 --retries 10 --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 \
    && pip install --no-cache-dir --default-timeout=1000 -r requirements.txt
COPY backend/app ./app
COPY data /data/registry
ENV MODEL_REGISTRY_PATH=/data/registry/models.json EXPERIMENTS_PATH=/data/registry/experiments.json
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
