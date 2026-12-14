# Software Tool Search

Recommends up to five software tools for a plain-language query. Python + FastAPI, local JSON dataset, no paid services or API keys.

## Setup, run and test (Windows)

Open this folder in your editor (e.g. Antigravity) and use its terminal:

```bat
.\setup.bat    :: installs Python if missing, creates .venv, installs packages, runs tests
.\run.bat      :: starts the app at http://127.0.0.1:8000
.\test.bat     :: runs the tests and rewrites test_output.txt
```

Manual equivalent:

```bat
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app
.venv\Scripts\python -m pytest -v
```

## API

`POST /search` with `{"query": "Create a logo and video"}` returns a list:

```json
[{"name": "Canva", "category": "Design", "url": "https://www.canva.com", "score": 89.2}, ...]
```

No match returns `[]`. Invalid input returns HTTP 422 with `{"error": "..."}`.
Interactive API docs: http://127.0.0.1:8000/docs

In PowerShell:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/search -Method Post -ContentType "application/json" -Body '{"query":"Canvaa"}'
```

## Layout

| Path | Contents |
|---|---|
| `app/data/tools.json` | 39 tools: name, category, description, keywords, url |
| `app/search.py` | Search and ranking logic |
| `app/main.py` | API and input validation |
| `app/static/index.html` | Basic browser page |
| `tests/test_search.py` | Automated tests |
