# Project 3 — Segment Anything Model API (CPU)

FastAPI REST API that performs automatic image segmentation using Meta's Segment Anything Model (SAM). Accepts an image upload and returns a colour-overlaid PNG showing all detected segments. This is the CPU-only variant. See [`project_3-deploy-gpu/`](../project_3-deploy-gpu/) for the GPU-accelerated version.

---

## What it does

Downloads the SAM `vit_b` (ViT-Base) model weights at build time and bakes them into the Docker image, so no download is required at container startup. At runtime, `SamAutomaticMaskGenerator` runs fully automatically — no prompts or point clicks needed — and returns a PNG with each detected segment coloured in a distinct overlay.

The demonstrated use case is **melanoma image segmentation**: sending a dermoscopy image to `/segment` and receiving a segmented PNG that highlights distinct regions.

---

## Tech stack

- Segment Anything Model — `vit_b` variant (`sam_vit_b_01ec64.pth`)
- PyTorch (CPU)
- FastAPI + Uvicorn
- Pillow, NumPy, OpenCV
- Docker
- Google Cloud Run

---

## Model weights

**SAM `vit_b`** — the ViT-Base variant of Meta's Segment Anything Model. Weights file: `sam_vit_b_01ec64.pth`, downloaded from `dl.fbaipublicfiles.com` during `docker build` and stored at `/app/models/` inside the image.

---

## Local usage

All commands are run from the `ai-engineer/` root directory.

**Step 1 — Build the CPU image**

```bash
docker build -t project-3-api-cpu:1.0 ./project_3-deploy-cpu
```

> The build will take several minutes — the SAM `vit_b` weights (~375 MB) are downloaded and baked into the image at this step.

**Step 2 — Run the container**

```bash
docker run --rm -p 8080:8080 project-3-api-cpu:1.0
```

**Step 3 — Health check**

```bash
curl -f "http://localhost:8080/health"
```

**Step 4 — Run inference**

The `/segment` endpoint accepts a multipart file upload and returns a segmented PNG image. The example below uses the included `melanoma.jpg` sample:

```bash
curl -X POST "http://localhost:8080/segment" \
  -H "accept: image/png" \
  -F "file=@melanoma.jpg" \
  --output segmented_melanoma.jpg
```

The segmented image is saved as `segmented_melanoma.jpg` in your current directory.

---

## Cloud Run deployment (CPU)

All commands are run from the `ai-engineer/` root directory. Replace `[YOUR_PROJECT_ID]` with your GCP project ID.

**Step 1 — Set variables**

```bash
PROJECT_ID="[YOUR_PROJECT_ID]"
REPO_NAME="repo-for-ai"
REGION_ARTIFACT_REGISTRY="us-central1"

IMAGE_NAME_CPU_LOCAL="project-3-api-cpu"
IMAGE_NAME_CPU_REMOTE="project-3-api-cpu-gcp"
IMAGE_TAG_CPU_LOCAL="1.0"
IMAGE_TAG_CPU_REMOTE="1.0"
REGION_CPU="us-central1"

SERVICE_NAME_CPU="project-3-api-cpu-gcp-serv"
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

curl -X POST "${SERVICE_URL_CPU}/segment" \
  -H "accept: image/png" \
  -F "file=@melanoma.jpg" \
  --output segmented_melanoma.jpg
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

| Method | Endpoint | Description | Request | Response |
|---|---|---|---|---|
| GET | `/health` | Health check | — | `{"status": "ok"}` |
| POST | `/segment` | Segment image, return overlay PNG | `multipart/form-data`, field `file` (any image format) | `image/png` — colour-overlaid segmentation |
| POST | `/segment-info` | Segment image, return JSON metadata | `multipart/form-data`, field `file` (any image format) | JSON with `num_masks` and per-mask area, bbox, IoU, stability scores |

The response from `/segment` includes an `X-Num-Masks` header with the count of detected segments.

---

## GPU version

For GPU-accelerated inference (significantly faster for large images), see [`project_3-deploy-gpu/`](../project_3-deploy-gpu/).
