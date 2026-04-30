# Project 2 — Ollama LLM API (GPU)

FastAPI REST API that serves text generation using the `llama3.2:1b` model via Ollama, GPU-accelerated. This is the GPU variant. See [`project_2-deploy-cpu/`](../project_2-deploy-cpu/) for the CPU-only version.

---

## What it does

Same as the CPU variant — the `llama3.2:1b` model is baked into the Docker image at build time via `ollama pull`, and a FastAPI app wraps the Ollama HTTP server. The difference is that the container is launched with `--gpus all`, which causes Ollama to automatically detect and use the available NVIDIA GPU for inference, significantly reducing generation latency.

---

## Tech stack

- Ollama (`llama3.2:1b` model baked into the image)
- FastAPI + Uvicorn
- Docker (with NVIDIA GPU support)
- Google Cloud Run (GPU instance)

---

## Model

**`llama3.2:1b`** — Meta's Llama 3.2 1B parameter model, pulled into the image during `docker build`. No download at runtime.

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
docker build -t project-2-api-gpu:1.0 ./project_2-deploy-gpu
```

> The build will take several minutes — the model weights (~1 GB) are downloaded and baked into the image at this step.

**Step 2 — Run the container with GPU access**

```bash
docker run --gpus all --rm -p 8080:8080 project-2-api-gpu:1.0
```

**Step 3 — Health check**

```bash
curl "http://localhost:8080/health"
```

**Step 4 — Run inference**

```bash
curl -X POST "http://localhost:8080/generate" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Explain what Docker is in simple words.", "stream": false}'
```

---

## Cloud Run deployment (GPU)

All commands are run from the `ai-engineer/` root directory. Replace `[YOUR_PROJECT_ID]` with your GCP project ID.

**Step 1 — Set variables**

```bash
PROJECT_ID="[YOUR_PROJECT_ID]"
REPO_NAME="repo-for-ai"
REGION_ARTIFACT_REGISTRY="us-central1"

IMAGE_NAME_GPU_LOCAL="project-2-api-gpu"
IMAGE_NAME_GPU_REMOTE="project-2-api-gpu-gcp"
IMAGE_TAG_GPU_LOCAL="1.0"
IMAGE_TAG_GPU_REMOTE="1.0"
REGION_GPU="us-east4"

SERVICE_NAME_GPU="project-2-api-gpu-gcp-serv"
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

curl -X POST "${SERVICE_URL_GPU}/generate" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Explain what Docker is in simple words.", "stream": false}'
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
| GET | `/health` | Health check (also checks Ollama is ready) | — |
| POST | `/generate` | Generate text from a prompt | `{"prompt": str, "stream": bool}` |

**`/generate` request body fields:**

| Field | Type | Default | Description |
|---|---|---|---|
| `prompt` | string | required | The input prompt |
| `stream` | boolean | `false` | Whether to stream the response (set to `false` for a single JSON response) |

---

## CPU version

For the CPU-only variant, see [`project_2-deploy-cpu/`](../project_2-deploy-cpu/).
