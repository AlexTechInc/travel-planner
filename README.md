# Travel Planner

Interview-ready CRUD API for planning travel projects and collecting artworks from the Art Institute of Chicago API.

## Stack

- Django 4.2
- Django REST Framework
- django-filter
- django-redis
- SQLite
- Docker Compose
- Pytest

## What is implemented

- Travel projects CRUD
- Nested project places endpoints
- Create a project together with places in one request
- Validation against the Art Institute of Chicago API before a place is stored
- Duplicate prevention per project
- Maximum 10 places per project
- Notes and visited status updates for project places
- Automatic project completion when all places are visited
- Deletion protection for projects that already contain visited places
- Basic Authentication for API endpoints
- Filtering, search, ordering, and pagination
- Redis caching for third-party artwork lookups
- Django admin as a simple management UI
- OpenAPI schema and a Postman collection

## Quick start

```bash
docker compose up --build
```

App URLs:

- API: `http://localhost:8000/api/projects/`
- OpenAPI schema: `http://localhost:8000/api/schema/`
- Django admin: `http://localhost:8000/admin/`
- Browsable API login: `http://localhost:8000/api-auth/login/`

Default admin credentials:

- Username: `admin`
- Password: `admin12345`

You can override defaults with environment variables or by copying `.env.example` into `.env`.

## Example requests

Create a project with places in one request:

```bash
curl -u admin:admin12345 \
  -H "Content-Type: application/json" \
  -X POST http://localhost:8000/api/projects/ \
  -d '{
    "name": "Chicago Museum Sprint",
    "description": "Weekend route through the museum",
    "start_date": "2026-05-01",
    "places": [
      {"external_id": 129884, "notes": "Must-see first"},
      {"external_id": 27992, "notes": "Compare with other impressionists"}
    ]
  }'
```

Add one more place:

```bash
curl -u admin:admin12345 \
  -H "Content-Type: application/json" \
  -X POST http://localhost:8000/api/projects/1/places/ \
  -d '{
    "external_id": 111628,
    "notes": "Good option for the final day"
  }'
```

Mark a place as visited:

```bash
curl -u admin:admin12345 \
  -H "Content-Type: application/json" \
  -X PATCH http://localhost:8000/api/projects/1/places/1/ \
  -d '{
    "notes": "Visited after lunch",
    "is_visited": true
  }'
```

## Filtering and pagination

Examples:

- `GET /api/projects/?is_completed=true`
- `GET /api/projects/?name=chicago`
- `GET /api/projects/?start_date_after=2026-05-01&start_date_before=2026-05-31`
- `GET /api/projects/1/places/?is_visited=false`
- `GET /api/projects/1/places/?search=monet`
- `GET /api/projects/?page=2`

## Tests

```bash
docker compose run --rm web pytest
```

## Postman collection

Collection file: [docs/travel_planner.postman_collection.json](docs/travel_planner.postman_collection.json)

## Assumptions

- The Art Institute API is used through the detail endpoint `/api/v1/artworks/{id}` for direct existence checks.
- A project may be created as a draft without places, because the task separately requires both project creation and adding places later. Once places are attached, the max 10 rule is enforced.
- The API is intentionally compact and interview-friendly rather than production-heavy.
