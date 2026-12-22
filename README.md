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
prevents a second submission for that scan while it stays open. Database
constraints and authenticated reviews are future work. **Print / save PDF**
opens the browser's print dialog. PDF availability depends on the device.
Predictions and feedback use local JSONL files in `backend/database/`.
Container replacement can discard these files.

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
3. With representative leaf photos, compare the original and heatmap, inspect the scores and open print preview. Completed scans write local history. Submitting feedback also creates a local record.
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
3. Each label keeps its highest-scoring view above or at the threshold. Grad-CAM runs once per retained label, using the same view and class. A lock protects the shared Grad-CAM hooks during each request.
4. The service assigns a UUID to the entire screening. The response and local history use the same `prediction_id`. A repeat upload starts a new screening.

| HTTP | Status | Meaning |
| --- | --- | --- |
| 200 | `success` | At least one score reaches the threshold. Each distinct match has a card, heatmap and solution. |
| 200 | `uncertain` | Every score falls below the threshold. The API includes the best candidates, `count=0` and an empty `predictions` list. |
| 400 | `rejected` | The leaf gate stopped the request. The response includes `gate_confidence`. |
| 400 | `error` | The upload failed a format, content, resolution or quality check. |
| 413 | `error` | The file exceeds the byte limit. |
| 422 | `error` | The required file field is missing or invalid. |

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

## Docker
```bash
docker compose up --build
```

## Limitations
AI-assisted screening only. Expert validation and field testing are mandatory.
