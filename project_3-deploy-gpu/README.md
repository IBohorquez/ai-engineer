# Project 3 — Segment Anything Model API (GPU)

FastAPI REST API that performs automatic image segmentation using Meta's Segment Anything Model (SAM), GPU-accelerated. Accepts an image upload and returns a colour-overlaid PNG showing all detected segments. This is the GPU variant. See [`project_3-deploy-cpu/`](../project_3-deploy-cpu/) for the CPU-only version.

---

## What it does

Same as the CPU variant — SAM `vit_b` weights are baked into the image at build time and `SamAutomaticMaskGenerator` runs automatically on any uploaded image. The difference is that CUDA-enabled PyTorch (`cu128`) is installed and the model is moved to the `cuda` device at startup, giving substantially faster segmentation on large or high-resolution images.

The demonstrated use case is **melanoma image segmentation**: sending a dermoscopy image to `/segment` and receiving a segmented PNG that highlights distinct regions.

---

## Tech stack

- Segment Anything Model — `vit_b` variant (`sam_vit_b_01ec64.pth`)
- PyTorch with CUDA (`cu128`)
- FastAPI + Uvicorn
- Pillow, NumPy, OpenCV
- Docker (with NVIDIA GPU support)
- Google Cloud Run (GPU instance)

---

## Model weights

**SAM `vit_b`** — the ViT-Base variant of Meta's Segment Anything Model. Weights file: `sam_vit_b_01ec64.pth`, downloaded from `dl.fbaipublicfiles.com` during `docker build` and stored at `/app/models/` inside the image.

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
docker build -t project-3-api-gpu:1.0 ./project_3-deploy-gpu
```

> The build will take several minutes — CUDA-enabled PyTorch and the SAM `vit_b` weights (~375 MB) are downloaded and baked into the image at this step.

**Step 2 — Run the container with GPU access**

```bash
docker run --gpus all --rm -p 8080:8080 project-3-api-gpu:1.0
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
  --output segmented_melanoma_gpu.jpg
```

The segmented image is saved as `segmented_melanoma_gpu.jpg` in your current directory.

---

## Cloud Run deployment (GPU)

All commands are run from the `ai-engineer/` root directory. Replace `[YOUR_PROJECT_ID]` with your GCP project ID.

**Step 1 — Set variables**

```bash
PROJECT_ID="[YOUR_PROJECT_ID]"
REPO_NAME="repo-for-ai"
REGION_ARTIFACT_REGISTRY="us-central1"

IMAGE_NAME_GPU_LOCAL="project-3-api-gpu"
IMAGE_NAME_GPU_REMOTE="project-3-api-gpu-gcp"
IMAGE_TAG_GPU_LOCAL="1.0"
IMAGE_TAG_GPU_REMOTE="1.0"
REGION_GPU="us-east4"

SERVICE_NAME_GPU="project-3-api-gpu-gcp-serv"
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

curl -X POST "${SERVICE_URL_GPU}/segment" \
  -H "accept: image/png" \
  -F "file=@melanoma.jpg" \
  --output segmented_melanoma_gpu.jpg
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

| Method | Endpoint | Description | Request | Response |
|---|---|---|---|---|
| GET | `/health` | Health check | — | `{"status": "ok"}` |
| POST | `/segment` | Segment image, return overlay PNG | `multipart/form-data`, field `file` (any image format) | `image/png` — colour-overlaid segmentation |
| POST | `/segment-info` | Segment image, return JSON metadata | `multipart/form-data`, field `file` (any image format) | JSON with `num_masks` and per-mask area, bbox, IoU, stability scores |

The response from `/segment` includes an `X-Num-Masks` header with the count of detected segments.

---

## CPU version

For the CPU-only variant (no GPU required), see [`project_3-deploy-cpu/`](../project_3-deploy-cpu/).
