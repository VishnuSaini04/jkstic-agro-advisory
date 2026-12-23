FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_ENV=production PORT=8000
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
RUN useradd --create-home --uid 10001 scanner && mkdir -p backend/database models \
    && chown scanner backend/database
COPY main.py predictor.py gradcam.py class_names.json solutions.json ./
COPY backend/*.py backend/
COPY backend/routes/ backend/routes/
COPY backend/schemas/ backend/schemas/
COPY backend/services/ backend/services/
COPY ml/ ml/
COPY models/best_model.pth models/leaf_gate.pth models/
COPY knowledgebase/ knowledgebase/
COPY templates/ templates/
COPY static/ static/
USER scanner
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '/health', timeout=4).close()"
CMD ["sh", "-c", "exec python -m uvicorn main:app --host 0.0.0.0 --port \"$PORT\" --workers 1 --no-server-header"]
