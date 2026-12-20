<<<<<<< HEAD

# Course Recommendation API

A FastAPI application that uses a trained LightGBM ranker to recommend
courses from a student's academic scores, subject interests, and aptitude.

## Requirements

- Python 3.10 or newer
- Windows, macOS, or Linux

## Setup

```powershell
python -m pip install -r requirements.txt
Set-Location frontend
npm.cmd install
npm.cmd run build
Set-Location ..
$env:CAREE_ADMIN_PASSWORD = Read-Host "Set a strong local admin password"
python main.py
```

The complete React web application and API will run at `http://127.0.0.1:8000`.
User records are stored locally in `data/careeswift.sqlite3` (excluded from Git).

## Local accounts and activity dashboard

Sign-up requires consent before the app stores a user's name, email, academic
profile, submitted quiz answers, recommendation options/results, and relevant
activity timestamps. Passwords are stored as PBKDF2 hashes. The app does not
record keystrokes, precise location, or detailed clickstream activity. Inactive
accounts and associated activity are deleted after 12 months without activity.

Set a private administrator password in PowerShell before starting the app:

```powershell
$env:CAREE_ADMIN_PASSWORD = Read-Host "Set a strong local admin password"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open the **CS** menu, select **Admin access**, and enter that password to view
signups and a user's consent, activity, profile choices, quiz answers, and
recommendation history. The admin password is not stored in the database; it
must be configured again in the environment when starting a new server process.
Keep the server bound to `127.0.0.1` for local-only use.

The database path can be changed with `CAREE_DB_PATH`. Use `CAREE_COOKIE_SECURE=1`
only when serving the application over HTTPS.

For React hot reload during frontend development:

```powershell
Set-Location frontend
npm.cmd run dev
```

## API documentation

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health check: `http://127.0.0.1:8000/health`

## Example request

```powershell
curl.exe -X POST "http://127.0.0.1:8000/recommend?top_k=5" `
  -H "Content-Type: application/json" `
  -d '{\"gender\":\"M\",\"stream\":\"Science\",\"physics\":85,\"chemistry\":78,\"mathematics\":92,\"interest_physics\":8,\"interest_chemistry\":6,\"interest_mathematics\":9,\"analytical\":8,\"numerical\":9}'
```

## Tests

With the API running:

```powershell
python -m pytest -q
python api_test.py
```
=======
# CareeSwift-Ai
>>>>>>> c2e5565e83e8276713d12dc90fa5f080eaf7c1b8
