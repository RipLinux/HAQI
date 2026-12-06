FROM python:3.11-slim-bookworm

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ONNX_E5_MODEL_DIR=/app/models/e5-onnx

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir "onnxruntime>=1.19,<2" "tokenizers>=0.20,<1" "numpy>=1.26,<3" \
    && mkdir -p /app/models/e5-onnx \
    && python -c "import urllib.request; base='https://huggingface.co/intfloat/multilingual-e5-small/resolve/main/onnx'; urllib.request.urlretrieve(base+'/model_qint8_avx512_vnni.onnx', '/app/models/e5-onnx/model.onnx'); urllib.request.urlretrieve(base+'/tokenizer.json', '/app/models/e5-onnx/tokenizer.json')"

COPY . .

RUN python -c "from app.modules.retrieval.embeddings.embedding_model import SentenceTransformerProvider; p=SentenceTransformerProvider('intfloat/multilingual-e5-small'); v=p.embed_query('تجديد بطاقة الرقم القومي'); assert len(v)==384, len(v); print('ONNX_E5_VERIFIED_DIM=', len(v))"

EXPOSE 8000

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
