# JKSTIC Agro-Advisory

JKSTIC Agro-Advisory helps growers screen leaf photos for possible crop diseases and browse guidance on cultivation, irrigation, fertilizers, organic farming, and equipment. The FastAPI application runs two PyTorch models on the CPU and provides a web interface, downloadable screening reports, and a staff review dashboard.

## Quick start

From the repository root, create a Python 3.11 virtual environment. On Windows, run these commands in PowerShell.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On Linux, use the following commands.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
```

Install the dependencies and start the server from the repository root.

```sh
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Open [the web app](http://127.0.0.1:8000/), [interactive API documentation](http://127.0.0.1:8000/docs), or [the health check](http://127.0.0.1:8000/health). The default configuration needs no external database.

## Screen a leaf

Upload a clear, well-lit JPEG, PNG, or WebP image. The maximum file size is 5 MiB, with up to 20 megapixels and 8,192 pixels per side. To use the API, send the image as the multipart field `file`.

```sh
curl -F "file=@leaf.jpg" http://127.0.0.1:8000/predict
```

The first model filters out non-leaf images. The classifier then checks image regions against [43 labels across 15 crops](class_names.json). Coverage varies by crop. For example, the model has only a healthy label for blueberry.

If no region reaches 70% confidence, the app marks the result as uncertain. For accepted matches, heatmaps highlight areas that influenced the prediction. Multiple matches can reflect different parts of the same photo.

**Screening limitations** — Lighting, background clutter, and overlapping symptoms can affect results. Field performance in Jammu and Kashmir still needs validation. Ask an agricultural expert to confirm the diagnosis before choosing a treatment.

## Storage and models

Local runs write screening metadata and feedback to `backend/database/` as JSON Lines. The repository includes both inference checkpoints, `models/leaf_gate.pth` and `models/best_model.pth`. Keep the classifier output order aligned with `class_names.json` and verify redistribution rights before publishing the weights or a container image.

## Tests

Run the test suite in the activated environment.

```sh
python -m pip install pytest==8.3.3
python -m pytest -q
```

## Production and staff access

Production requires Supabase. Apply the [SQL migrations](supabase/migrations/) in filename order, then set these environment variables on the server. See [.env.example](.env.example) for optional settings.

| Variable | Value |
| --- | --- |
| `APP_ENV` | `production` |
| `STORAGE_BACKEND` | `supabase` |
| `SUPABASE_URL` | `https://<project-ref>.supabase.co` |
| `SUPABASE_KEY` | Server-side `sb_secret_…` key stored in the host's secret manager |

Serve the app over HTTPS with one Uvicorn worker. If a reverse proxy terminates TLS, set `FORWARDED_ALLOW_IPS` to its trusted addresses and forward the original request scheme.

For each reviewer, create a verified Supabase Auth account and add a matching row in `public.profiles` using the account UUID as `id`, a display name, and the role `expert` or `administrator`. Staff sign in at `/staff/` to review screenings and feedback. Administrators can also view aggregate statistics and export filtered records.
