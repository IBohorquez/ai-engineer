# Project 4 — YOLO Segmentation API (CPU)

FastAPI REST API that performs instance segmentation using the `yolo11n-seg` model. Accepts an image upload and returns either an annotated segmentation PNG or a JSON with detection details. This is the CPU-only variant. See [`project_4-deploy-gpu/`](../project_4-deploy-gpu/) for the GPU-accelerated version.

---

## What it does

Downloads `yolo11n-seg` weights at build time and bakes them into the Docker image, so no model download is required at container startup. At runtime the YOLO model runs inference on any uploaded image and exposes two endpoints: `/segment` returns an annotated PNG with coloured instance masks drawn over each detected object, and `/segment-info` returns a JSON payload with class name, confidence score, and bounding box for every detected object.

The demonstrated use case is **people segmentation in street scenes**.

---

## Tech stack

- YOLO (`yolo11n-seg` model baked into the image)
- Ultralytics
- PyTorch (CPU)
- FastAPI + Uvicorn
- Pillow, NumPy, OpenCV
- Docker
- Google Cloud Run

---

## Model

**`yolo11n-seg`** — the nano segmentation variant of YOLO11, downloaded from the Ultralytics GitHub releases during `docker build` and stored at `/app/models/yolo11n-seg.pt` inside the image.

---

## Local usage

All commands are run from the `ai-engineer/` root directory.

**Step 1 — Build the CPU image**

```bash
docker build -t project-4-api-cpu:1.0 ./project_4-deploy-cpu
```

**Step 2 — Run the container**

```bash
docker run --rm -p 8080:8080 project-4-api-cpu:1.0
```

**Step 3 — Health check**

```bash
curl -f "http://localhost:8080/health"
```

**Step 4 — Run inference**

Both endpoints in one shot using `people_street.png` from the repo root:

```bash
FILE=people_street.png
curl -X POST "http://localhost:8080/segment" \
  -F "file=@$FILE" -o yolo_segmented_people_street.png && \
curl -X POST "http://localhost:8080/segment-info" \
  -F "file=@$FILE" -o results_people_street.json
```

`yolo_segmented_people_street.png` — annotated image with instance masks.  
`results_people_street.json` — JSON with class, confidence, and bounding box per detected object.

---

## Cloud Run deployment (CPU)

All commands are run from the `ai-engineer/` root directory. Replace `[YOUR_PROJECT_ID]` with your GCP project ID.

**Step 1 — Set variables**

```bash
PROJECT_ID="[YOUR_PROJECT_ID]"
REPO_NAME="repo-for-ai"
REGION_ARTIFACT_REGISTRY="us-central1"

IMAGE_NAME_CPU_LOCAL="project-4-api-cpu"
IMAGE_NAME_CPU_REMOTE="project-4-api-cpu-gcp"
IMAGE_TAG_CPU_LOCAL="1.0"
IMAGE_TAG_CPU_REMOTE="1.0"
REGION_CPU="us-central1"

SERVICE_NAME_CPU="project-4-api-cpu-gcp-serv"
PORT=8080
MEMORY_CPU="8Gi"
CPU_COUNT=4
TIMEOUT=300
CONCURRENCY=1

IMAGE_URI_CPU="${REGION_ARTIFACT_REGISTRY}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${IMAGE_NAME_CPU_REMOTE}:${IMAGE_TAG_CPU_REMOTE}"
```

> `REGION_ARTIFACT_REGISTRY` is where the Docker image is stored in Artifact Registry (always `us-central1`). It is kept as a separate variable from `REGION_CPU` because in the GPU variant the deploy region differs from the registry region.

**Step 2 — Tag for Artifact Registry**

```bash
docker tag "${IMAGE_NAME_CPU_LOCAL}:${IMAGE_TAG_CPU_LOCAL}" "${IMAGE_URI_CPU}"
```

**Step 3 — Push to Artifact Registry**

```bash
docker push "${IMAGE_URI_CPU}"
```

**Step 4 — Deploy to Cloud Run**

```bash
gcloud run deploy "${SERVICE_NAME_CPU}" \
  --image "${IMAGE_URI_CPU}" \
  --region "${REGION_CPU}" \
  --port "${PORT}" \
  --memory "${MEMORY_CPU}" \
  --cpu "${CPU_COUNT}" \
  --timeout "${TIMEOUT}" \
  --concurrency "${CONCURRENCY}" \
  --allow-unauthenticated
```

**Step 5 — Get the service URL**

```bash
SERVICE_URL_CPU=$(gcloud run services describe "${SERVICE_NAME_CPU}" \
  --region "${REGION_CPU}" --format="value(status.url)")
```

**Step 6 — Health check and inference**

```bash
curl -f "${SERVICE_URL_CPU}/health"

FILE=people_street.png
curl -X POST "${SERVICE_URL_CPU}/segment" \
  -F "file=@$FILE" -o yolo_segmented_people_street.png && \
curl -X POST "${SERVICE_URL_CPU}/segment-info" \
  -F "file=@$FILE" -o results_people_street.json
```

**Step 7 — Cleanup**

Delete the service when done to avoid ongoing GCP costs:

```bash
gcloud run services delete "${SERVICE_NAME_CPU}" --region "${REGION_CPU}" --quiet

# Verify deletion
gcloud run services list --region "${REGION_CPU}"
```

---

## API reference

| Method | Endpoint | Description | Body |
|---|---|---|---|
| GET | `/health` | Health check | — |
| POST | `/segment` | Run segmentation, return annotated PNG | `multipart/form-data`, field `file` (any image format) |
| POST | `/segment-info` | Run segmentation, return detection JSON | `multipart/form-data`, field `file` (any image format) |

**`/segment-info` response fields:**

| Field | Type | Description |
|---|---|---|
| `device` | string | Inference device (`cpu`) |
| `num_objects` | int | Number of detected objects |
| `objects` | array | Per-object details (see below) |
| `has_masks` | boolean | Whether mask data is available |

Each element of `objects`:

| Field | Type | Description |
|---|---|---|
| `class_id` | int | COCO class index |
| `class_name` | string | Human-readable class label (e.g. `"person"`) |
| `confidence` | float | Detection confidence score (0–1) |
| `bbox_xyxy` | array | Bounding box `[x1, y1, x2, y2]` in pixels |

---

## GPU version

For GPU-accelerated inference, see [`project_4-deploy-gpu/`](../project_4-deploy-gpu/).
