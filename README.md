# Pantry Pilot

Keep track of food already in the kitchen and plan meals around ingredients that need using.

![Pantry Pilot interface](docs/preview.png)

## Inventory and recipe matching

Inventory entries have a name, quantity, category and use-by date. The server calculates days remaining and excludes past-date ingredients from recipe matches. The in-code recipe catalogue uses exact ingredient names (case-insensitive).

A score of 100% means all listed ingredients are present. Quantities and food safety are not assessed. Recipes are sorted by percentage match, then by the number of matching ingredients due within three days.

| Method | Endpoint |
| --- | --- |
| GET | /api/pantry |
| POST | /api/items |
| DELETE | /api/items/{id} |

## Local development

Python 3.11+ and Node.js 20+ are required. Run the following commands from the project directory.

Start the API:

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

Start Vite in a second terminal:

```sh
cd frontend
npm ci
npm run dev
```

- Web interface: http://localhost:5173
- API documentation: http://localhost:8000/docs

To run both on port 8000, stop the Vite server, run `npm run build` inside `frontend/` and restart Uvicorn.

The default database is `backend/app.sqlite3`. It is created on first startup with sample records. Set the `APP_DB_PATH` environment variable to change the database location. To reset, stop the API and remove the database file.

## Tests

```sh
python -m unittest discover -s tests -v
```

## Scope

React, Vite, FastAPI and SQLite. The app is intended for local, single-user use. There is no login or user isolation; add appropriate access controls before deploying to a public server.
