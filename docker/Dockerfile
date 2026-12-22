FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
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
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
