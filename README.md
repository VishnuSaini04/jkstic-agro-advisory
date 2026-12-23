# JKSTIC Agro-Advisory: Farmer Friendly Cloud-Based Agricultural Advisory Service

## Background & Problem
This project implements a cloud-based agricultural advisory prototype aligned with the JKSTIC applied research proposal. It extends beyond disease detection to include advisory dissemination modules (PoP/GAP, irrigation, fertilizer, organic guidance, equipment linkage, and feedback loops).

## Features
- FastAPI backend with `/health`, `/predict`, `/classes`, `/crops`, advisory endpoints, and `/feedback`.
- Responsive HTML homepage with a camera and file upload workflow, Grad-CAM heatmaps and disease information.
- ML inference pipeline with image validation, top-3 predictions, confidence levels, and uncertain-result handling.
- Structured advisory and crop knowledgebase modules.
- Feedback logging for field validation readiness.
- Training/evaluation scaffolding and institutional reporting docs.

## Architecture
`main.py` serves the website in `templates/` and `static/` and registers the
routers in `backend/routes/`. The prediction service calls `predictor.py`,
which loads the two models and registers Grad-CAM once per server process.
`backend.main:app` imports the same FastAPI application for compatibility.
The advisory routes read the JSON files in `knowledgebase/`.

## Step 6 website
The homepage at `/` links to the detector at `/#detect`, farm advisory at
`/#advisory`, the screening walkthrough at `/#how`, supported crops at
`/#crops` and project information at `/#about`. These links work in the
same HTML page. The API reference remains available at `/docs`.

| Files | Previous behavior | Current behavior |
| --- | --- | --- |
| `main.py`, `backend/services/advisory_service.py` | The website received no crop lists. | Jinja receives the detector's actual labels, upload limits and each guide's available crops. Fertilizer guidance for wheat does not imply screening support for wheat. |
| `templates/index.html` | Scanning required a separate navigation step. | Upload and camera buttons open the picker on Home. Selecting a file takes you to preview. Only **Analyse leaf** sends the file to FastAPI. The supported crops list is searchable. |
| `static/style.css` | The image spanned the screen and phone navigation was inside a menu. | A split layout keeps the field near its natural size. A bottom navigation bar places the scanner within reach on phones. Print styles hide navigation and controls. |
| `static/green-rice-field-with-cottages-and-early-morning-trees-photo.jpg`, `static/leaf-scan.webp`, `static/advisory-topics.webp` | The homepage stretched a small photograph and loaded the full PNG illustrations. | The field appears behind a decorative example leaf. The website loads compressed WebP images. The original PNG remains available. |
| `tests/test_api.py` | Tests checked the detector entry point and API routes. | Additional checks cover internal links, photo and illustration delivery, all trained labels and crop options for each guide. |

The crop, irrigation, fertilizer, organic farming and farm practices guides
cover 17 crops. The 15 scanner crops are apple, bell pepper (capsicum),
blueberry, cashew, cherry, grape, maize, orange, peach, potato, raspberry,
soybean, squash, strawberry and tomato. Rice and wheat have growing guides only.
The orange guide covers sweet orange and the squash guide covers summer squash.
Cashew guidance describes tropical conditions. Verify local feasibility first.

Screening limits come from the trained labels. Blueberry, raspberry and
soybean have only healthy labels. Orange and squash each have one disease
label and no healthy label. A healthy match cannot rule out disease.
Open a growing guide from a scanner crop or the Farm advisory section.
The backend maps names such as `Pepper, Bell` and `capsicum` to `bell pepper`.

Choose a crop, then use the related guide buttons to keep that crop selected.
Irrigation advice changes with the selected growth stage. Farm practices use
the crop record, including harvest and storage. The equipment guide describes
tools and links to the government's FARMS service. It has no live listings.

The JSON records link to the regional crop manuals and supporting references
used to write them. Check the applicable zone, elevation, cultivar and season.
Guide content and treatment notes still require local expert review.
Use local soil testing for fertilizer rates.

After a successful or uncertain scan, **Give feedback** passes the screening
UUID through the existing `image_id` field of `POST /feedback`. The page
prevents a second submission for that scan while it stays open. Supabase
also enforces a single rating per prediction. Open **View report** to save
a standalone HTML copy or print it. PDF availability depends on the device.
Container replacement can discard records stored in local mode.

Before public deployment, verify the website usage rights for the supplied
field photo. The matching [Vecteezy listing](https://www.vecteezy.com/photo/7520273-green-rice-field-with-cottages-and-early-morning-trees)
credits Montian Noowong and marks the image as Pro.

<details>
<summary>Artwork prompt for the decorative leaf</summary>

The built-in image generator produced the transparent leaf exported as
`static/leaf-scan.webp`. The viewfinder is drawn with CSS. The illustration
is independent of any model prediction.

```text
Photorealistic botanical cutout, a single fresh and fully open broad healthy green apple tree leaf on its curved pale green petiole, isolated on true transparent alpha background as a web design asset. Landscape 5:4 canvas. The leaf runs diagonally from its stem at the LOWER RIGHT to an elegant pointed tip near the UPPER LEFT. Large blade, asymmetric natural ovate shape with a slightly curled rim, gently rippled fine serrated edges, clear thick light yellow-green central vein, intricate sharp branched veins, detailed texture, and sparse realistic tiny glistening dew beads with a few medium drops. Three-quarter view almost face on. Let the upper side be light luminous fresh spring green with golden sunlight from upper left shining through, lower side deep emerald with realistic contrast, edges rim lit. Beautiful realistic natural irregularity and tiny organic details. ONE single magnificent leaf, no other leaves or objects, no hand, no labels or text, no artificial effects, no cast shadow. Full leaf blade within frame, fills almost entire frame, 3 percent margins for the tip and contour, stem continues down right to the bottom right corner. No outlines, zero background. Premium commercial macro botanical photograph.
```
</details>

<details>
<summary>Artwork prompt for the six advisory topics</summary>

The built-in image generator produced `static/advisory-topics.png` with a
transparent background. The homepage uses the supplied photograph separately.

```text
Use case: illustration-story. A single wide TRANSPARENT sprite sheet for the agricultural website. Landscape canvas aspect 3:2 divided into EXACTLY 3 equal columns and 2 equal rows of invisible square cells. Exactly six beautifully composed isolated botanical and farming illustrations, one centered in each cell, with plentiful transparent space between. They are small iconic still lifes for an illustrated field guide, with balanced equally sized compositions. Make each subject occupy 70 percent width and 68 percent height of its own square. Style is artisanal gouache editorial nature illustration, clean cut out edges, fine engraved details, textured brush strokes with olive green, marigold and terracotta color accents, sophisticated and bright. Strong readable shapes, very small soft strokes at base for grounding. No people, no text, no writing, no numbers, no visible dividing lines, no backgrounds, no squares, no circles. Specific six subjects:
TOP LEFT at 16.67% x 25%: a little pair of showy ripe RED tomatoes with green vine leaves.
TOP MIDDLE at 50% x 25%: a turquoise blue galvanized watering can with its spout pointing to the left, a few fresh blue drops falling.
TOP RIGHT at 83.33% x 25%: ochre canvas sack of granulated fertilizer with tiny white granules spilling out, a green leaf emblem on front.
BOTTOM LEFT at 16.67% x 75%: fresh bright green seedling sprouting from dark compost with two earthworms.
BOTTOM MIDDLE at 50% x 75%: a detailed vintage red farm TRACTOR in 3/4 view with dark wheels, facing left.
BOTTOM RIGHT at 83.33% x 75%: a small open cream field notebook with a green cover and golden wheat ears laid across the pages diagonally, no text.
Plain transparent background with true alpha. Keep everything wholly inside its own cell. No glow, border, or frame.
```
</details>

## Step 8 — Supabase storage

The default `local` mode writes JSONL files under `backend/database/`.
Switching to `supabase` sends new scan summaries and feedback to PostgreSQL
through the Supabase Data API. Older local records stay on your computer.
The crop guides continue to use the JSON knowledge base.

### 1. Choose one way to create the tables

Open the [Supabase dashboard](https://supabase.com/dashboard) and check the
project and branch shown in the top bar. A GitHub link alone does not give
FastAPI access to the database. Check **Project Settings → Integrations →
GitHub** before pushing. This repository uses working directory `.`.

Review the [migration](supabase/migrations/20261222000000_screening_storage.sql).
It creates four new tables. Check Table Editor for existing tables with the
same names first. If they exist, compare the schemas before continuing.

| Table | Purpose |
| --- | --- |
| `profiles` | Links an expert or administrator to Supabase Auth. |
| `predictions` | Uses the scan UUID as its primary key. Stores the best class and score and a small list of matches. |
| `feedback` | Links one rating and optional comments and location to a prediction. |
| `expert_reviews` | Stores decisions separately from farmer feedback and model results. |

- **GitHub deployment enabled** — A push or merge to the configured production
  branch can run pending migrations. Review the change before pushing, then
  verify the deployment in Supabase. Skip the manual SQL step.
- **Manual SQL Editor** — Keep automatic production deployment off. In
  PowerShell, copy the SQL with the command below. In the correct project,
  choose **SQL Editor → New query**, paste the SQL, review it and run once.
  This route does not register a CLI migration version. Reconcile migration
  history before enabling automatic deployment later.

```powershell
Get-Content -Raw -Encoding UTF8 -LiteralPath .\supabase\migrations\20261222000000_screening_storage.sql | Set-Clipboard
```

Check the four tables in Table Editor. The migration enables row level
security, revokes direct access for browser roles, and grants the backend
role inserts on the required prediction and feedback columns. The app has
no public history reader. Neither a scan ID nor an API key establishes user
identity. Until login is added, anyone with a valid scan ID could submit the
first rating for it. Treat scan IDs as private. Expert and profile writes
are outside this step.

### 2. Start the backend from PowerShell

Confirm the Data API is enabled for the public schema. Copy the project URL
from the project home page. Under **Project Settings → API Keys**, use a
dedicated backend secret key starting with `sb_secret_`. Keep the key in the
server process. Never paste it into chat, GitHub, HTML, screenshots or a
command line. The application reads process environment variables at startup.
`.env.example` documents the names and is not loaded automatically.

Run from the project root in a fresh PowerShell session. The URL prompt takes
the HTTPS project URL without a path. Paste the key only at the masked prompt.
If the existing server occupies port 8000, stop it with Ctrl+C first.

```powershell
$env:SUPABASE_URL = Read-Host 'Supabase project URL'
$secret = Read-Host 'Supabase server secret key' -AsSecureString
try {
    $env:SUPABASE_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    $env:STORAGE_BACKEND = 'supabase'
    .\.venv\Scripts\python.exe -B -m uvicorn main:app --host 127.0.0.1 --port 8000
} finally {
    Remove-Item Env:SUPABASE_KEY, Env:SUPABASE_URL, Env:STORAGE_BACKEND -ErrorAction SilentlyContinue
    $secret.Dispose()
}
```

The process uses the installed HTTPX client. No Supabase SDK or database
password is needed. Set `MODEL_VERSION` before startup only when you know
which trained checkpoint version is running. Otherwise the field is null.
To return to local mode, stop this server and start the application in a
fresh terminal with `STORAGE_BACKEND=local`.

### 3. Verify a real write

In a second PowerShell window, check the active mode.

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' | Select-Object status, model_status, storage_backend
```

The health response shows configuration only. To verify persistence, open
the [leaf scanner](http://127.0.0.1:8000/#detect), run one accepted or
uncertain scan, note its scan ID and submit one rating with no personal
information. In SQL Editor replace the placeholder with that ID.

```sql
select p.id, p.created_at, p.confidence_level, f.feedback_type
from public.predictions as p
left join public.feedback as f on f.prediction_id = p.id
where p.id = 'PASTE-SCAN-UUID-HERE'::uuid;
```

Expect one row and the chosen feedback type. A rejected image has no scan
ID. The following read-only check should show four rows with RLS enabled
and no anonymous or signed-in client privileges.

```sql
select relname, relrowsecurity,
       has_any_column_privilege('anon', oid, 'SELECT, INSERT, UPDATE') as anon_access,
       has_any_column_privilege('authenticated', oid, 'SELECT, INSERT, UPDATE') as client_access
from pg_class
where relnamespace = 'public'::regnamespace
  and relname in ('profiles', 'predictions', 'feedback', 'expert_reviews');
```

### Failure handling and retention

- Only the server sends an API key. Photos, filenames, heatmaps and treatment
  text are excluded from scan history. For uncertain or multiple results the
  single crop, diagnosis and health fields are null. The top model class
  remains available as a score label.
- A write failure leaves the screening result visible with
  `history_saved=false`. Feedback is unavailable for that scan. Failed
  Supabase writes never switch to local files. A timeout can leave the final
  database state unknown. Check the scan ID before retrying.
- Feedback requires a matching ID and one of the four website ratings. In
  Supabase mode, a missing or duplicate scan returns HTTP 409. A storage
  outage returns HTTP 503. Comments are limited to 500 characters.
- There is no automatic expiry. Operators retain records until they choose
  to remove them. Deleting a prediction also removes linked feedback and
  reviews. Removing a profile clears its links to stored scans and reviews.
  Review retention and privacy requirements before accepting public data.
- Run `.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider` in
  local mode. Tests simulate database responses and do not prove a hosted
  connection.

See the Supabase guides on [GitHub deployments](https://supabase.com/docs/guides/deployment/branching/github-integration),
[server keys](https://supabase.com/docs/guides/getting-started/api-keys)
and [Data API grants](https://supabase.com/docs/guides/api/securing-your-api).

## Step 9 — Farmer feedback

Deploy [the correction migration](supabase/migrations/20261222000001_feedback_correction.sql)
after the Step 8 migration. Leave the original migration unchanged. With GitHub
production deployment enabled, review the migration before pushing and check
its deployment status afterwards. Restart FastAPI and refresh the browser.

The website submits the scan UUID automatically. The stored prediction is
the source of the model label. An incorrect rating can include a suggested
correction of up to 160 characters. District is optional. Other feedback
requires comments. Public requests containing expert fields are rejected.
Expert accounts and authenticated reviews belong to Step 10.

Local mode checks the scan and previous ratings under a single-process lock.
Use Supabase for multiple workers. A missing scan or repeated rating returns
409. A malformed ID or invalid form returns 422. Earlier ratings remain
unchanged. Verify a fresh correction in SQL Editor after deployment.

```sql
select p.predicted_class, f.feedback_type, f.suggested_correction, f.created_at
from public.feedback f join public.predictions p on p.id = f.prediction_id
order by f.created_at desc limit 5;
```

## Step 10 — Staff dashboard and interviewer demo

Open [staff access](http://127.0.0.1:8000/staff/) or choose **Expert** on
the homepage. The scanner and guides remain public.

### Give an interview demonstration

1. Choose **Enter as Demo Expert**. This works in local mode before deploying
   the staff migration. No demo password or Supabase account is needed.
2. Select **Low confidence**, filter and open the tomato case. Compare the
   top model label with the farmer's suggestion. The eight cases are fictional.
3. Choose **Correct model label**, enter an example correction and save.
   Open the review history and filter for corrected cases.
4. Choose **Reset demo** to start over or **Exit demo** to end the session.

The demo stores up to 20 review entries per fictional case in memory for
that browser session. It never queries production, creates a live expert
account or grants CSV access. A localhost link works only on the machine
running FastAPI. For a remote interview use screen sharing or the HTTPS
address of a deployed app followed by `/staff/`.

### Set up real staff access

1. Review and deploy [the staff migration](supabase/migrations/20261222000002_staff_review.sql)
   after Steps 8 and 9. With GitHub production deployment on, pushing to
   `main` can apply it. Check migration status before continuing.
2. In Supabase Authentication → Users, create a dedicated verified account
   for each real staff member. Use a unique private password and copy the
   intended account's UUID. Do not give interviewers these credentials.
3. In SQL Editor, as the project owner, replace the placeholder with that
   UUID and run the following once for an expert.

```sql
insert into public.profiles (id, name, role)
values ('REPLACE-WITH-AUTH-UUID'::uuid, 'Crop reviewer', 'expert');
```

For a separate administrator use their own UUID, name and the role
`administrator`. To revoke staff access change their profile role to
`user`. Review the UUID before making any role changes.

4. Start FastAPI with the Step 8 Supabase environment and sign in under
   **Expert**. Verify each account separately. Experts can browse the
   queue, read farmer feedback and append decisions. Administrators can
   also see counts, seven-day trends, confidence and crop distributions,
   and download a filtered CSV. Treat exported records as private.
5. To verify a real review, check the new row in `expert_reviews` for
   the expected scan and reviewer UUID. The original prediction stays
   unchanged. There is no stored photo. Choose inconclusive if evidence
   is insufficient.

### How access works

FastAPI sends passwords to Supabase Auth for verification. It keeps access
tokens server-side, checks the profile role on protected requests and never
uses a browser-supplied reviewer ID. The browser receives an opaque HTTP-only
cookie. Sessions last up to 30 minutes, may expire earlier with the token,
and end on logout or server restart. Use a single worker for this prototype.
Use HTTPS outside localhost and configure trusted proxy headers when
deploying behind a TLS proxy. Before scaling, add shared session storage
and rate limiting. The first version loads the case list in batches before
filtering and computing aggregates. Move that work into PostgreSQL for
large datasets.

The staff migration grants the backend role access to screening and
feedback fields, profiles and review history. It grants no direct client
access. Protect the backend secret and never use it in browser code.
See [Supabase password authentication](https://supabase.com/docs/guides/auth/passwords)
and [Data API access controls](https://supabase.com/docs/guides/api/securing-your-api).

## Step 11 — Downloadable screening report

1. Open the [scanner](http://127.0.0.1:8000/#detect) and analyse a photo.
   Choose **View report** below a completed result. A rejection or failed
   upload does not create a report.
2. Review the scan ID, time, scores and any matching labels. The UTC
   completion time from FastAPI is displayed in the browser's local time zone.
   Each possible match begins on a separate printed page. Uncertain results
   omit a diagnosis and heatmap. A history write failure is marked on the report.
3. Uncheck **Include photo and heatmaps** for a text-only copy. The scan
   ID remains in the document. Keep exports private.
4. **Download HTML** creates an offline document with embedded styles.
   If included, the original photo is re-encoded with a maximum side of
   1200 pixels. **Print / save PDF** opens the browser print dialog.
   Choose Save as PDF where available. A4 layout and margins are provided
   by the print stylesheet. Turn off browser headers and footers if necessary.
5. **Back to results** returns to the current scan. Download before changing
   photos or refreshing. Resetting clears the in-page report. Saved files
   remain on your device.

The browser builds the report from the current response and preview.
There is no second upload or report-storage endpoint. General field practices
come from the crop guides and still require local review. Treatment recipes,
dosages and later expert reviews are excluded. A report is a snapshot of
the screening, not an expert diagnosis.

## Step 12 — CPU inference

Each server process warms both models once on a single inference worker.
That worker decodes and scores one image at a time. The API accepts up to
three more scans while it is busy. This limit applies after multipart parsing.
Start with one server process because each additional process loads its own models.

CPU classification uses PyTorch's channels-last layout. Only Grad-CAM needs
gradients, and it computes them from the selected feature map. OpenCV and
NumPy handle resizing and normalization. The original training notebook
still needs Albumentations separately.

### Local measurements

Windows, Python 3.10.20, PyTorch 2.9.1 CPU, eight PyTorch threads.
Each version ran in a fresh Python process. Scan and heatmap times are
medians of four runs. Import time includes loading and warming both models.

| Measurement | Before | Step 12 |
| --- | ---: | ---: |
| App import and warmup | 8.38 s | 6.84 s |
| Working set after warmup | 475 MiB | 391 MiB |
| 260 × 260 scan with one overlay | 236 ms | 111 ms |
| 1024 × 1024 scan with one overlay | 838 ms | 538 ms |
| Single Grad-CAM calculation | 180 ms | 43 ms |
| Slowest of three concurrent 260 × 260 API requests | 1064 ms | 391 ms |
| Peak working set across these checks | 877 MiB | 519 MiB |

A separate burst of five simultaneous 5000 × 4000 JPEG uploads peaked at
618 MiB. Four scans completed within 2.5 seconds and one received HTTP 503.
Allow memory headroom and repeat the checks on the deployment host.
The API checks used FastAPI's test client with history writes disabled.

The existing ONNX classifier took 1434 ms for 17 views with OpenCV DNN on
this CPU. PyTorch took 439 ms and supports Grad-CAM, so it remains the
runtime. Both produced the same top three labels on all 17 test views.

### Repeat the scan timings in PowerShell

Run this from the project root. The synthetic JPEGs normally fail the leaf
check. This temporary Python process runs the check, overrides its result
and uses a zero threshold to exercise classification and heatmap generation.
It writes no screening records. These timings exclude network and database
time and provide no measure of disease detection accuracy.

```powershell
@'
import os
from statistics import median
from time import perf_counter
os.environ["STORAGE_BACKEND"] = "local"
start = perf_counter()
import main, predictor as p
print("Import and warmup (s)", round(perf_counter() - start, 2))
import cv2, numpy as np

gate = p.non_leaf_probability
def benchmark_gate(*args):
    gate(*args)
    return 0.0

p.non_leaf_probability = benchmark_gate
for size in (260, 1024):
    pixels = np.random.default_rng(1200).integers(0, 256, (size, size, 3), dtype=np.uint8)
    photo = cv2.imencode(".jpg", pixels, [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes()
    times = []
    for _ in range(4):
        start = perf_counter()
        result = p.predict(photo, conf_threshold=0.0)
        times.append(1000 * (perf_counter() - start))
    print(size, "median ms", round(median(times), 1), "overlays", result["count"])
'@ | .\.venv\Scripts\python.exe -B -
```

## Installation
Use Python 3.11 for the Docker CPU build. Docker and local FastAPI use the
root [`requirements.txt`](requirements.txt). It selects CPU builds of PyTorch
and torchvision and uses headless OpenCV for image processing.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, create the environment with `py -3.11 -m venv .venv` and activate
it in PowerShell with `.\.venv\Scripts\Activate.ps1`. Use the same installation
step as above.

For local tests, install the test runner and FastAPI test client dependencies
with `python -m pip install pytest==8.3.3 httpx==0.28.1`, then run `python -m pytest`.

## Check an existing setup in PowerShell

Use the following commands from a checkout that already has a virtual environment.
Change the first path if you keep the project elsewhere.

```powershell
Set-Location -LiteralPath 'V:\Projects\stic-agro-advisory-project-main'
Get-Location
Get-Content -LiteralPath .\requirements.txt
.\.venv\Scripts\python.exe -V
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q --durations=5
```

The full Python path selects this project's interpreter without activating it.
`-V` shows its version. The deployment target is Python 3.11. `pip check`
checks the installed packages for missing or incompatible dependencies.
`-B` skips Python bytecode files and `-p no:cacheprovider` disables the pytest
cache. `-q` prints a short summary and `--durations=5` shows the slowest tests.

To follow a prediction from the web server to the model, search for the
function calls and run one test with verbose output.

```powershell
Select-String -Path .\main.py, .\backend\main.py -Pattern 'include_router|from main import app'
Select-String -Path .\backend\routes\prediction_routes.py, .\backend\services\prediction_service.py -Pattern 'predict_image|predictor.predict|save_prediction_log'
Select-String -Path .\predictor.py -Pattern '_image_regions|_classify_regions|gradcam.generate'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider .\tests\test_prediction.py -k unified_prediction_response -v
```

`Select-String` reports the matching file and line number. The `-k` filter
selects two cases of the same test. They exercise the success and uncertain
paths through FastAPI's in-memory client without starting a server or writing
screening logs. The test uses a synthetic image, forces the gate to accept it
and changes the threshold to exercise both paths. The classifier and successful
result's Grad-CAM calculation use the actual checkpoint.

## Run the website and API
From the project root with the virtual environment active, run

```bash
python main.py
```

Keep that terminal running and open [the website](http://127.0.0.1:8000/),
[API documentation](http://127.0.0.1:8000/docs) or [health status](http://127.0.0.1:8000/health).
Press Ctrl+C to stop the server. For development with automatic reload, use
`python -m uvicorn main:app --reload` instead.

The previous Streamlit client remains in `frontend/streamlit_app.py` for
reference. Running it separately requires Streamlit and Requests.

### Preview Step 6 from PowerShell

From the project folder, run the website tests and then launch the local app.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider .\tests\test_api.py -v
.\.venv\Scripts\python.exe -B -m uvicorn main:app --host 127.0.0.1 --port 8000
```

The first command exercises the website in memory. The second starts
Uvicorn with the FastAPI object named `app` in `main.py`. Wait for startup,
then open [the homepage](http://127.0.0.1:8000/). Stop the preview with Ctrl+C.

1. Check the navigation and all six topics at desktop and phone widths. Try wheat under fertilizers and rice under organic farming.
2. Choose **Scan a leaf**. Try drag-and-drop, browsing, an invalid file and changing the photo during analysis.
3. With representative leaf photos, compare the original and heatmap, inspect the scores and open print preview. Verify completed scans and feedback in the configured storage backend.
4. Check camera capture on a phone during the HTTPS demonstration. The local address above only serves the computer running the app.

## Model Placement
The detector uses `ml/model_loader.py` to load
`models/best_model.pth` (EfficientNet-B2) and `models/leaf_gate.pth` (MobileNetV2).
Keep `class_names.json` alongside `main.py` with the original training indices.
Missing or incompatible checkpoints stop startup. A successful load sets
`model_status` to `loaded` in the `/health` response.

## Prediction flow
Send a JPEG, PNG or WebP file up to 5 MB as multipart field `file` to
`POST /predict`. The image must be at most 20 million pixels, with neither
side longer than 8192 pixels. After resizing to fit within 1024 × 1024,
both sides must be at least 64 pixels. Near-blank images are rejected.

1. MobileNetV2 processes a 224 × 224 view. A non-leaf score above 70% stops the request before disease classification.
2. EfficientNet-B2 scores the full photo and up to 16 windows of 260 × 260 pixels, four inputs at a time. Window positions depend on image size.
3. Each label keeps its highest-scoring view above or at the threshold. Grad-CAM runs once per retained label, using the same view and class. The single inference worker keeps the shared Grad-CAM hook isolated between scans.
4. The service assigns a UUID to the entire screening. The response and local history use the same `prediction_id`. A repeat upload starts a new screening.

| HTTP | Status | Meaning |
| --- | --- | --- |
| 200 | `success` | At least one score reaches the threshold. Each distinct match has a card, heatmap and solution. |
| 200 | `uncertain` | Every score falls below the threshold. The API includes the best candidates, `count=0` and an empty `predictions` list. |
| 400 | `rejected` | The leaf gate stopped the request. The response includes `gate_confidence`. |
| 400 | `error` | The upload failed a format, content, resolution or quality check. |
| 413 | `error` | The file exceeds the byte limit. |
| 422 | `error` | The required file field is missing or invalid. |
| 503 | `error` | All four scan slots are occupied. Wait at least three seconds before retrying, as requested by `Retry-After: 3`. |

Upload errors and rejections include both `message` and `detail`. Only completed
screenings get a prediction ID. Local JSONL history includes UTC time, status,
the leading score and label, and a summary of each match. It omits filenames,
photos, heatmaps and treatment text. If a write fails, the server logs the
failure and returns the completed result. That ID may be missing from history.

### Reading the scores

The top-level `predicted_class`, numeric `confidence` and `top_3` describe the
single highest-scoring view. Each card has its own `top_3`, numeric
`confidence_score`, `confidence_level` and display string `confidence`.
Scores below 70% are Low, scores from 70% to under 85% are Moderate, and
scores from 85% are High by default. These are model scores for a particular
view. They cannot tell a farmer the probability that a diagnosis is correct.

`count` is the number of distinct labels retained. The original `multi_leaf`
field is true when this count exceeds one. Overlapping windows may describe
the same leaf. Different matches can include both healthy and diseased labels.
Retake the photo with a single leaf in focus if the views disagree.

### Step 5 implementation guide

| Files | Previous behavior | What changed and why |
| --- | --- | --- |
| `backend/config.py`, `ml/preprocessing.py` | A small compressed file could expand into a very large image before resizing. | Check pixel count and side length before creating the thumbnail to bound decoding work. |
| `predictor.py` | Direct predictions defaulted to a 0% threshold and a 1024 × 1024 photo produced a single batch of 37 inputs. | Use the configured threshold for both entry points and bound the number of windows and batch size to reduce peak work. |
| `ml/predict.py`, `ml/confidence.py`, `ml/disease_advisory.py` | Only the winning region had ranked labels. Generic disease advice could appear for healthy or uncertain results. | Rank each match separately, apply the configured thresholds consistently and adapt advice to the outcome. |
| `main.py`, `backend/routes/prediction_routes.py`, `backend/schemas/common.py` | The old schema omitted cards and the website could miss validation messages. | FastAPI now validates and documents the combined response. File field validation errors include a readable message. |
| `backend/services/prediction_service.py`, `backend/services/prediction_log_service.py` | Logs contained the original filename and only the leading label, with no shared ID. | Link the response and log with one UUID, keep a compact list of matches and handle storage errors. |
| `templates/index.html` | The site treated distinct labels as separate leaves and could show a result after changing the photo. | Identify possible matches, explain scores, flag unreviewed treatments and ignore outdated responses. |
| `tests/test_prediction.py`, `tests/test_preprocessing.py`, `tests/test_confidence.py`, `tests/test_invalid_image.py` | Tests covered basic inference and uploads. | Add regression checks for bounds, ranking, IDs, logs, errors and multiple matches. |

The automated tests check integration and output consistency. Labeled healthy
and diseased leaf photos are still needed to evaluate the effect of changing
window spacing. Treatment information in `solutions.json` awaits expert review.

## Dataset/Training/Evaluation
Training modules are scaffolded under `training/`; extend `train.py` and `evaluate.py` with your data pipeline and metrics.

## Production preparation and Docker

The Docker build includes the two PyTorch checkpoints listed under Model
Placement. Commit both with the application so a fresh clone can build the
same model version. Anyone with repository or image access can extract them.
Keep other training checkpoints, ONNX exports and credentials out of Git.

The Linux CPU container runs as UID 10001 with one Uvicorn worker. A single
worker keeps staff sessions in one process and avoids duplicate model loads.
The image defaults to production. Compose defaults to local development and
publishes the app on loopback only. Its named volume keeps local history
separate from the Windows checkout.

### Local container check

Use a new PowerShell window in the project root with Docker Compose available.
These commands explicitly select local storage for this session.

```powershell
$env:APP_ENV = "development"
$env:STORAGE_BACKEND = "local"
$env:PORT = "8000"
docker compose config --quiet
docker compose up --build --detach --wait
docker compose ps
Invoke-RestMethod "http://127.0.0.1:$env:PORT/health"
docker compose down
```

Expect `status=ok`, `model_status=loaded` and `storage_backend=local`.
The health check confirms application startup and model loading. It does
not make a database request.

### Hosting settings

- Set `APP_ENV=production` and `STORAGE_BACKEND=supabase`. Use the host's
  runtime settings for `SUPABASE_URL` and secret storage for `SUPABASE_KEY`.
  Production startup rejects missing credentials and local storage.
- Route traffic to the container's `PORT` (default 8000). Use HTTPS for the
  public site. When a proxy terminates TLS, set `FORWARDED_ALLOW_IPS` to
  trusted proxy addresses and have the proxy set the forwarded scheme.
  The staff page rejects plain HTTP in production.
- Set an upload limit at the proxy that allows 5 MiB plus multipart overhead.
  Check memory during simultaneous scans and test staff login after deployment.

## Limitations
AI-assisted screening only. Expert validation and field testing are mandatory.
