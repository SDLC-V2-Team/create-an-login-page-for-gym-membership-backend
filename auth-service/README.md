# Gym Authentication Service

Backend API that validates gym member credentials using **bcrypt** (ADR-001) and
persists accounts in **PostgreSQL** (ADR-002). Built with **FastAPI** (Python).

## Stack

| Concern        | Choice                          | ADR     |
|----------------|---------------------------------|---------|
| Language       | Python 3.12                     | —       |
| Framework      | FastAPI + Uvicorn               | —       |
| Password hash  | bcrypt (cost factor ≥ 10)        | ADR-001 |
| Database       | PostgreSQL via SQLAlchemy       | ADR-002 |
| Sessions       | JWT bearer tokens               | —       |

## Endpoints

| Method | Path                  | Description                          |
|--------|-----------------------|--------------------------------------|
| GET    | `/health`             | Liveness probe                       |
| POST   | `/api/auth/register`  | Create a gym member account          |
| POST   | `/api/auth/login`     | Validate credentials, issue token    |
| GET    | `/api/auth/me`        | Return the authenticated user        |

## Local development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then edit secrets
uvicorn app.main:app --reload
```

The service auto-creates tables on startup. Visit the interactive docs at
`http://localhost:8000/docs`.

## Tests

```bash
pip install pytest
pytest
```

## Docker

```bash
docker build -t gym-auth-service .
docker run -p 8000:8000 --env-file .env gym-auth-service
```
