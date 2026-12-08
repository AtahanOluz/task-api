# Task Manager API

A REST API for managing personal tasks, built with **FastAPI**, **SQLAlchemy** and **SQLite**. Users register, log in with **JWT** authentication, and manage their own tasks. Every user can only see and change their own data.

## Features

- User registration and login (passwords hashed with bcrypt)
- JWT bearer-token authentication with expiry
- Full task CRUD: create, read, update (partial), delete
- Filtering by status and priority, plus pagination (`limit` / `offset`)
- Ownership checks: users cannot read or modify each other's tasks
- Input validation with Pydantic (proper `422` errors)
- Interactive API docs generated automatically (Swagger UI)
- Automated tests with `pytest`, each running on an isolated in-memory database

## Tech Stack

Python 3 · FastAPI · SQLAlchemy 2.0 · SQLite · PyJWT · bcrypt · pytest

## Project Structure

```
task-api/
├── app/
│   ├── main.py          # app setup and router registration
│   ├── database.py      # engine, session, Base
│   ├── models.py        # User and Task tables
│   ├── schemas.py       # request/response models
│   ├── security.py      # password hashing and JWT helpers
│   ├── deps.py          # get_current_user dependency
│   └── routers/
│       ├── auth.py      # /auth/register, /auth/login
│       └── tasks.py     # /tasks endpoints
├── tests/test_api.py
├── pytest.ini
└── requirements.txt
```

## Getting Started

```bash
git clone https://github.com/YOUR-USERNAME/task-api.git
cd task-api
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs** for the interactive documentation. Use the **Authorize** button after logging in to try protected endpoints.

Set a real secret before any real use:

```bash
set SECRET_KEY=a-long-random-string        # Windows
# export SECRET_KEY=a-long-random-string   # macOS / Linux
```

## API Overview

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/auth/register` | Create an account | No |
| POST | `/auth/login` | Get an access token | No |
| POST | `/tasks` | Create a task | Yes |
| GET | `/tasks` | List own tasks (`done`, `priority`, `limit`, `offset`) | Yes |
| GET | `/tasks/{id}` | Get one task | Yes |
| PATCH | `/tasks/{id}` | Update fields of a task | Yes |
| DELETE | `/tasks/{id}` | Delete a task | Yes |
| GET | `/health` | Health check | No |

### Example

```bash
# register and log in
curl -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d "{\"username\":\"alice\",\"password\":\"secret123\"}"
curl -X POST http://127.0.0.1:8000/auth/login -d "username=alice&password=secret123"

# create a task with the returned token
curl -X POST http://127.0.0.1:8000/tasks -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" -d "{\"title\":\"Write README\",\"priority\":\"high\"}"
```

## Running the Tests

```bash
pytest
```

## Design Decisions

- **404 instead of 403** for other users' tasks, so the existence of a task is not leaked.
- **Partial updates** with `PATCH` and `exclude_unset`, so only sent fields change.
- **Dependency injection** for the DB session and current user, which makes the tests easy to isolate.

## Roadmap

- Docker setup
- PostgreSQL and Alembic migrations
- Refresh tokens
- Task due dates and tags
- Rate limiting
<!--  -->