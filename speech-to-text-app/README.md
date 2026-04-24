# Speech-to-Text App

## Local run

```bash
cp .env.example .env
docker compose up --build
```

Frontend: `http://localhost`

## Development

```bash
cd frontend && npm install && npm run dev
cd backend && pip install -r requirements.txt && uvicorn app.main:socket_app --reload --host 0.0.0.0 --port 8000
cd ml-service && pip install -r requirements.txt && uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
cd worker && pip install -r requirements.txt && PYTHONPATH=../backend celery -A app.celery_app:celery_app worker --loglevel=info
```

## Docker deploy

```bash
cp .env.example .env
docker compose up -d --build
```
