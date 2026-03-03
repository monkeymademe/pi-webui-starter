# Raspberry Pi Flask WebUI Starter

Bootstrap-first Flask starter template for quickly launching Raspberry Pi web projects with authentication, admin controls, and reusable project scaffolding.

## What this template includes

- Flask app factory structure with modular routes
- SQLite + Flask-SQLAlchemy + Flask-Migrate
- Login/logout + forced password change flow
- Admin/user roles and admin-only pages
- Project configuration page (title, description, owner, registration toggle)
- User management (create, role update, delete safeguards)
- Profile page (user details, password change, avatar upload, Gravatar fallback)
- Theme switcher (Light / Dark / Auto) with persistence
- CSRF protection (Flask-WTF)
- Account lockout after repeated failed login attempts
- Basic notification center
- Audit log page for important actions
- Starter API blueprint (`/api/me`)
- Health endpoint (`/health`)
- Docker + docker-compose files
- Test scaffold with pytest

## Quick start

```bash
git clone <your-repo-url>
cd pi-webui-starter
./setup_db.sh
.venv/bin/python run.py
```

Open: `http://localhost:5000`

Default admin account:

- username: `admin`
- password: `admin`

You will be required to change password on first sign in.

## Environment configuration

Copy and edit:

```bash
cp .env.example .env
```

Key environment variables:

- `SECRET_KEY`
- `DATABASE_URL` (defaults to `sqlite:///starter.db`)
- `REQUIRE_EMAIL_VERIFICATION`
- `ENABLE_PASSWORD_RESET`
- `MAX_LOGIN_ATTEMPTS`
- `ACCOUNT_LOCK_MINUTES`

## Database commands

```bash
flask --app run.py db upgrade
flask --app run.py seed
```

## Running tests

```bash
source .venv/bin/activate
pytest -q
```

## Docker

```bash
docker compose up --build
```

## Using this as a true starter template

Recommended workflow:

1. Keep this repo as your upstream template (`pi-webui-starter`)
2. Create a new project repo from it (GitHub "Use this template")
3. In each project repo, add this template as a second remote:

```bash
git remote add starter git@github.com:<your-user>/pi-webui-starter.git
git fetch starter
```

Then:

- Pull template improvements into projects with `git merge starter/main`
- Push reusable project fixes back to template using a branch + PR

This lets your template improve over time without blocking project-specific work.

## Project structure

```text
app/
  __init__.py
  auth_routes.py
  api_routes.py
  routes.py
  models.py
  templates/
migrations/
tests/
run.py
setup_db.sh
```

## License

Choose and add a license file before publishing (for example MIT).
