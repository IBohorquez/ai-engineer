# Project 2 — Ollama LLM API (CPU)

FastAPI REST API that serves text generation using the `llama3.2:1b` model via Ollama. This is the CPU-only variant. See [`project_2-deploy-gpu/`](../project_2-deploy-gpu/) for the GPU-accelerated version.

---

## What it does

Packages the `llama3.2:1b` model directly inside the Docker image at build time (`ollama pull` runs during `docker build`), so there is no model download at container startup. At runtime, Ollama starts as a background process and a FastAPI app wraps its HTTP API, exposing a `/generate` endpoint.

---

## Tech stack

- Ollama (`llama3.2:1b` model baked into the image)
- FastAPI + Uvicorn
- Docker
- Google Cloud Run

---

## Model

**`llama3.2:1b`** — Meta's Llama 3.2 1B parameter model, quantised and served via Ollama. The model is pulled into the image during `docker build` using `ollama pull`, so the container starts immediately with no download required at runtime.

---

## Local usage

All commands are run from the `ai-engineer/` root directory.

**Step 1 — Build the CPU image**

```bash
docker build -t project-2-api-cpu:1.0 ./project_2-deploy-cpu
```

> The build will take several minutes — the model weights (~1 GB) are downloaded and baked into the image at this step.

**Step 2 — Run the container**

```bash
docker run --rm -p 8080:8080 project-2-api-cpu:1.0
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

## Cloud Run deployment (CPU)

All commands are run from the `ai-engineer/` root directory. Replace `[YOUR_PROJECT_ID]` with your GCP project ID.

**Step 1 — Set variables**

```bash
PROJECT_ID="[YOUR_PROJECT_ID]"
REPO_NAME="repo-for-ai"
REGION_ARTIFACT_REGISTRY="us-central1"

IMAGE_NAME_CPU_LOCAL="project-2-api-cpu"
IMAGE_NAME_CPU_REMOTE="project-2-api-cpu-gcp"
IMAGE_TAG_CPU_LOCAL="1.0"
IMAGE_TAG_CPU_REMOTE="1.0"
REGION_CPU="us-central1"

SERVICE_NAME_CPU="project-2-api-cpu-gcp-serv"
PORT=8080
MEMORY_CPU="4Gi"
CPU_COUNT=2
TIMEOUT=300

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

curl -X POST "${SERVICE_URL_CPU}/generate" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Explain what Docker is in simple words.", "stream": false}'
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
| GET | `/health` | Health check (also checks Ollama is ready) | — |
| POST | `/generate` | Generate text from a prompt | `{"prompt": str, "stream": bool}` |

**`/generate` request body fields:**

| Field | Type | Default | Description |
|---|---|---|---|
| `prompt` | string | required | The input prompt |
| `stream` | boolean | `false` | Whether to stream the response (set to `false` for a single JSON response) |

---

## GPU version

For GPU-accelerated inference, see [`project_2-deploy-gpu/`](../project_2-deploy-gpu/).
