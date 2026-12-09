# FastAPI Social Media API

Asynchronous REST API built with FastAPI, SQLAlchemy 2.0 (`asyncpg`), PostgreSQL, and Alembic.

## Features

- **User Authentication**: JWT-based Bearer authentication (`PyJWT`) with `bcrypt` password hashing
- **Post Management**: Full async CRUD (`GET`, `POST`, `PUT`, `DELETE`) with pagination, search, ownership checks, and aggregated vote counts
- **Voting System**: Idempotent like/unlike toggling on posts
- **Async Database Layer**: PostgreSQL via `asyncpg` and SQLAlchemy `AsyncSession`
- **Migrations**: Alembic schema migrations
- **Containerization**: Multi-stage Docker build with development and production Compose configurations

## Quick Start

### Local Development

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   ```bash
   cp .env.example .env
   ```
   Update `DATABASE_*` and `SECRET_KEY` in `.env`.

4. Apply database migrations:
   ```bash
   alembic upgrade head
   ```

5. Start the API server:
   ```bash
   uvicorn app.main:app --reload
   ```

### Docker Compose

Copy `.env.example` to `.env`, then run:

```bash
docker compose -f docker-compose-dev.yml up --build
```

API docs are available at `http://localhost:8000/docs`.

## API Endpoints

### Health / Root
- `GET /` - Service status

### Authentication
- `POST /login` - Authenticate with OAuth2 form (`username`, `password`) and receive a JWT

### Users
- `POST /users/` - Create a new user
- `GET /users/{id}` - Get user by ID

### Posts (requires Bearer token)
- `GET /posts/` - List posts with vote counts (`limit`, `skip`, `search`)
- `GET /posts/{id}` - Get a single post with vote count
- `POST /posts/` - Create a post
- `PUT /posts/{id}` - Update an owned post
- `DELETE /posts/{id}` - Delete an owned post

### Votes (requires Bearer token)
- `POST /vote/` - Cast (`dir: 1`) or remove (`dir: 0`) a vote on a post

## Testing

Ensure PostgreSQL is running and configured via `.env` or environment variables, then run:

```bash
pytest -v
```
