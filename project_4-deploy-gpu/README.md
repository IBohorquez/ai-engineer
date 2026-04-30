# Project 4 — YOLO Segmentation API (GPU)

FastAPI REST API that performs instance segmentation using the `yolo11n-seg` model, GPU-accelerated. Accepts an image upload and returns either an annotated segmentation PNG or a JSON with detection details. This is the GPU variant. See [`project_4-deploy-cpu/`](../project_4-deploy-cpu/) for the CPU-only version.

---

## What it does

Same as the CPU variant — `yolo11n-seg` weights are baked into the Docker image at build time and YOLO inference runs on any uploaded image. The difference is that the container uses `pytorch/pytorch:2.7.0-cuda12.8-cudnn9-runtime` as its base image and auto-detects the available CUDA GPU at startup, giving faster inference.

The demonstrated use case is **people segmentation in street scenes**.

---

## Tech stack

- YOLO (`yolo11n-seg` model baked into the image)
- Ultralytics
- PyTorch with CUDA (`cuda12.8-cudnn9`)
- FastAPI + Uvicorn
- Pillow, NumPy, OpenCV
- Docker (with NVIDIA GPU support)
- Google Cloud Run (GPU instance)

---

## Model

**`yolo11n-seg`** — the nano segmentation variant of YOLO11, downloaded from the Ultralytics GitHub releases during `docker build` and stored at `/app/models/yolo11n-seg.pt` inside the image.

---

## GPU requirements

**Local:**
- A CUDA-compatible NVIDIA GPU
- [nvidia-container-toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) installed and configured for Docker

**Cloud Run:**
- GPU quota must be requested and approved in the `us-east4` region
- Instance type: `nvidia-l4`

---

## Local usage

All commands are run from the `ai-engineer/` root directory.

**Step 1 — Build the GPU image**

```bash
docker build -t project-4-api-gpu:1.0 ./project_4-deploy-gpu
```

**Step 2 — Run the container with GPU access**

```bash
docker run --gpus all --rm -p 8080:8080 project-4-api-gpu:1.0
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

## Cloud Run deployment (GPU)

All commands are run from the `ai-engineer/` root directory. Replace `[YOUR_PROJECT_ID]` with your GCP project ID.

**Step 1 — Set variables**

```bash
PROJECT_ID="[YOUR_PROJECT_ID]"
REPO_NAME="repo-for-ai"
REGION_ARTIFACT_REGISTRY="us-central1"

IMAGE_NAME_GPU_LOCAL="project-4-api-gpu"
IMAGE_NAME_GPU_REMOTE="project-4-api-gpu-gcp"
IMAGE_TAG_GPU_LOCAL="1.0"
IMAGE_TAG_GPU_REMOTE="1.0"
REGION_GPU="us-east4"

SERVICE_NAME_GPU="project-4-api-gpu-gcp-serv"
PORT=8080
GPU_COUNT=1
GPU_TYPE="nvidia-l4"
CPU_FOR_GPU_USE=4
MEMORY_CPU_FOR_GPU="16Gi"
TIMEOUT=300
CONCURRENCY=1
MAX_INSTANCES=1

IMAGE_URI_GPU="${REGION_ARTIFACT_REGISTRY}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${IMAGE_NAME_GPU_REMOTE}:${IMAGE_TAG_GPU_REMOTE}"
```

> `REGION_ARTIFACT_REGISTRY` is always `us-central1` — this is where the Docker image is stored in Artifact Registry. `REGION_GPU` (`us-east4`) is where the Cloud Run service is deployed. The image URI always uses `REGION_ARTIFACT_REGISTRY`, never `REGION_GPU`.

**Step 2 — Tag for Artifact Registry**

```bash
docker tag "${IMAGE_NAME_GPU_LOCAL}:${IMAGE_TAG_GPU_LOCAL}" "${IMAGE_URI_GPU}"
```

**Step 3 — Push to Artifact Registry**

```bash
docker push "${IMAGE_URI_GPU}"
```

**Step 4 — Deploy to Cloud Run with GPU**

```bash
gcloud run deploy "${SERVICE_NAME_GPU}" \
  --image "${IMAGE_URI_GPU}" \
  --region "${REGION_GPU}" \
  --port "${PORT}" \
  --gpu "${GPU_COUNT}" \
  --gpu-type "${GPU_TYPE}" \
  --cpu "${CPU_FOR_GPU_USE}" \
  --memory "${MEMORY_CPU_FOR_GPU}" \
  --timeout "${TIMEOUT}" \
  --concurrency "${CONCURRENCY}" \
  --max-instances "${MAX_INSTANCES}" \
  --no-gpu-zonal-redundancy \
  --allow-unauthenticated
```

**Step 5 — Get the service URL**

```bash
SERVICE_URL_GPU=$(gcloud run services describe "${SERVICE_NAME_GPU}" \
  --region "${REGION_GPU}" --format="value(status.url)")
```

**Step 6 — Health check and inference**

```bash
curl -f "${SERVICE_URL_GPU}/health"

FILE=people_street.png
curl -X POST "${SERVICE_URL_GPU}/segment" \
  -F "file=@$FILE" -o yolo_segmented_people_street.png && \
curl -X POST "${SERVICE_URL_GPU}/segment-info" \
  -F "file=@$FILE" -o results_people_street.json
```

**Step 7 — Cleanup**

Delete the service when done to avoid ongoing GCP costs:

```bash
gcloud run services delete "${SERVICE_NAME_GPU}" --region "${REGION_GPU}" --quiet

# Verify deletion
gcloud run services list --region "${REGION_GPU}"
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
| `device` | string | Inference device (`cuda` or `cpu`) |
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

## CPU version

For the CPU-only variant (no GPU required), see [`project_4-deploy-cpu/`](../project_4-deploy-cpu/).
