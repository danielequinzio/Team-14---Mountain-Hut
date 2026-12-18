# Backend

FastAPI + SQLModel API for the Mountain Hut service. Data is stored in a local SQLite database (`MountainHut.db`), created automatically on startup.

Requires Python 3.10 or newer.

## Windows

Open a terminal in `backend`, then run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
fastapi dev app/main.py
```

## Unix / macOS

Open a terminal in `backend`, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
fastapi dev app/main.py
```

The first four commands are needed only once. Next time, just activate the virtual environment and start the server:

```bash
source .venv/bin/activate      # Windows: .\.venv\Scripts\Activate.ps1
fastapi dev app/main.py
```

## Using the API

The backend starts on:

```text
http://localhost:8000
```

### CORS

CORS is enabled for local frontends on ports `3000`, `5173`, and `8080`
(both `localhost` and `127.0.0.1`). To use another frontend origin, set
`CORS_ORIGINS` in `backend/.env` as a comma-separated list:

```text
CORS_ORIGINS=http://localhost:4200,https://frontend.example.com
```

Origins must include the scheme and port, but not a trailing path. The server
allows credentials, methods, and headers, so do not configure `*` as an origin.

### Authentication

The authentication endpoints use JSON, except for `/token`, which remains
available for the OAuth2 form used by Swagger:

- `POST /register` with `name`, `surname`, `email`, `mobile_number`, and
  `password`; `notes` and `emergency_contact` are optional;
- `POST /login` with `email` and `password`;
- `POST /logout` to invalidate the browser cookie;
- `GET /users/me` to verify the current session.

After a successful login, the server sets an HttpOnly `session` cookie
containing the signed token. The frontend must send cookies on cross-origin
requests, for example with `fetch(..., { credentials: "include" })`.
The cookie is not readable from JavaScript. `SESSION_COOKIE_SECURE` must be
set to `true` when the backend is served over HTTPS.

The Swagger UI (interactive docs, where every endpoint can be tried) is available at:

```text
http://localhost:8000/docs
```

`fastapi dev` restarts the server automatically when a file is saved. Stop it with `Ctrl+C`.
To run without auto-reload, use `fastapi run app/main.py` instead.

## Adding a dependency

Install the package, then add it to `requirements.txt` so the rest of the team gets it too:

```bash
python -m pip install <package>
python -m pip freeze > requirements.txt
```

The CI installs from `requirements.lock`, which pins every package with its hashes. Regenerate it after every change to `requirements.txt` (needs [uv](https://docs.astral.sh/uv/)) and commit both files:

```bash
uv pip compile requirements.txt --universal --generate-hashes --only-binary :all: --python-version 3.12 -o requirements.lock
```

## Tests and coverage

With the virtual environment active, run all the tests in `backend_test/` (unit + integration) with coverage from `backend`:

```bash
python -m pytest
```

The settings are in `pyproject.toml`, so no extra options are needed. Coverage is measured on the app code in `app/` only.

Reports:

- the terminal shows a table with the coverage percentage and the uncovered line numbers;
- an HTML report is written to `htmlcov/`; open `htmlcov/index.html` in a browser.

To run a single file or test:

```bash
python -m pytest backend_test/unitTest/test_get_ticket.py
python -m pytest -k not_found
```

### E2E
To run the e2e tests make sure the `server is online` and run this command with newman (pay attention to be in the `backend/backend_test/e2e` folder):
```bash
newman run TestFileE2E
```

The collections need a freshly seeded db (they book the seeded slots and log in with the seeded staff accounts), for example:

```bash
DATABASE_URL=sqlite:////tmp/mh_e2e.db SEED_DATA=true fastapi dev app/main.py
```

`MH_E2E_staff_booking.postman_collection.json` covers an employee booking on behalf of a hiker:

1. the hiker has an account: the employee finds it by email (`/profileCheck`) and books for them (`/booking/hiker/{id}`);
2. the email is not registered: the employee creates the account (`/registerHiker`) and books;
3. the email is not registered: the employee adds a temporary guest without email (`/registerGuest`) and books.

It also checks the refusals along the way (no login, badly formed or duplicate email, double booking, a hiker calling the staff endpoints).

`MH_E2E_staff_change_booking.postman_collection.json` covers the staff rearranging the bookings of a slot: seeing them (`GET /booking/slot/{id}`), changing slot, party size and requirements (`PATCH /booking/staff/{id}`) and moving a party to other tables (`PATCH /booking/{id}/tables`). After the changes and the refusals it reads the bookings and the seats of the slot again. It creates its own slots and hikers, so it can be repeated on the same db.
