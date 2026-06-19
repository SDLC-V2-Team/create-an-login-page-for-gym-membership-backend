# Gym Authentication Database

PostgreSQL database (ADR-002) storing gym member accounts including usernames
and **bcrypt-hashed** passwords (ADR-001). Plaintext passwords are never stored.

## Schema

`users` table:

| Column            | Type          | Notes                         |
|-------------------|---------------|-------------------------------|
| `id`              | SERIAL PK     | Auto-increment                |
| `username`        | VARCHAR(64)   | Unique, indexed               |
| `email`           | VARCHAR(255)  | Unique, indexed               |
| `hashed_password` | VARCHAR(255)  | bcrypt hash                   |
| `created_at`      | TIMESTAMPTZ   | Defaults to `now()`           |

## Run locally

```bash
cp .env.example .env
docker compose up -d
```

The SQL files under `init/` are executed automatically on first container
startup. Connection string for the Authentication Service:

```
postgresql+psycopg2://gym_user:gym_password@localhost:5432/gym_auth
```

## Reset

```bash
docker compose down -v   # removes the pg_data volume
```
