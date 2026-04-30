# Project 1 — Inference API

FastAPI REST API that loads a trained scikit-learn `LinearRegression` model and serves house price predictions. This is the second stage of the two-image pipeline — you must run [`project_1-train/`](../project_1-train/) first to generate `model.joblib`.

---

## What it does

Loads `model.joblib` at startup and exposes a `/predict` endpoint that accepts the 8 California Housing features as JSON and returns the predicted median house value (in units of $100,000).

---

## Tech stack

- Python 3.11
- FastAPI + Uvicorn
- scikit-learn
- pandas
- joblib
- Docker
- Google Cloud Run

---

## Prerequisite

`model.joblib` must exist in this directory before you build the image. Generate it by running the training container:

```bash
docker build -t project-1-trainer:1.0 ./project_1-train
docker run --rm -v $(pwd):/workspace project-1-trainer:1.0
```

See [`project_1-train/README.md`](../project_1-train/README.md) for details.

---

## Local usage

All commands are run from the `ai-engineer/` root directory.

**Step 1 — Build the inference API image**

```bash
docker build -t project-1-api:1.0 ./project_1-deploy
```

**Step 2 — Run the container**

```bash
docker run --rm -p 8080:8080 project-1-api:1.0
```

**Step 3 — Health check**

```bash
curl -f "http://localhost:8080/health"
```

**Step 4 — Run inference**

```bash
curl -X POST "http://localhost:8080/predict" \
  -H "Content-Type: application/json" \
  -d '{
        "MedInc": 8.3252,
        "HouseAge": 41.0,
        "AveRooms": 6.9841,
        "AveBedrms": 1.0238,
        "Population": 322.0,
        "AveOccup": 2.5556,
        "Latitude": 37.88,
        "Longitude": -122.23
      }'
```

---

## Cloud Run deployment

All commands are run from the `ai-engineer/` root directory. Replace `[YOUR_PROJECT_ID]` with your GCP project ID.

**Step 1 — Set variables**

```bash
PROJECT_ID="[YOUR_PROJECT_ID]"
REGION="us-central1"
REGION_ARTIFACT_REGISTRY="us-central1"
REPO_NAME="repo-for-ai"
IMAGE_NAME="project-1-api-gcp"
IMAGE_TAG="1.0"
IMAGE_URI="${REGION_ARTIFACT_REGISTRY}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${IMAGE_NAME}:${IMAGE_TAG}"
SERVICE_NAME="project-1-api-gcp-serv"
MAX_INSTANCES=1
```

> `REGION_ARTIFACT_REGISTRY` is the region where the Docker image is stored in Artifact Registry (always `us-central1`). `REGION` is the region where the Cloud Run service is deployed. For project 1 both are `us-central1`, but they are kept as separate variables to match the pattern used in projects 2, 3, and 4.

**Step 2 — Build and push with Cloud Build**

```bash
gcloud builds submit ./project_1-deploy --tag "${IMAGE_URI}"
```

**Step 3 — Deploy to Cloud Run**

```bash
gcloud run deploy "${SERVICE_NAME}" \
  --image "${IMAGE_URI}" \
  --region "${REGION}" \
  --max-instances "${MAX_INSTANCES}" \
  --allow-unauthenticated
```

**Step 4 — Get the service URL**

```bash
SERVICE_URL=$(gcloud run services describe "${SERVICE_NAME}" \
  --region "${REGION}" --format="value(status.url)")
```

**Step 5 — Health check**

```bash
curl -f "${SERVICE_URL}/health"
```

**Step 6 — Run inference**

```bash
curl -X POST "${SERVICE_URL}/predict" \
  -H "Content-Type: application/json" \
  -d '{
        "MedInc": 8.3252,
        "HouseAge": 41.0,
        "AveRooms": 6.9841,
        "AveBedrms": 1.0238,
        "Population": 322.0,
        "AveOccup": 2.5556,
        "Latitude": 37.88,
        "Longitude": -122.23
      }'
```

**Step 7 — Cleanup**

Delete the service when done to avoid ongoing GCP costs:

```bash
gcloud run services delete "${SERVICE_NAME}" --region "${REGION}" --quiet

# Verify deletion
gcloud run services list --region "${REGION}"
```

---

## API reference

| Method | Endpoint | Description | Body |
|---|---|---|---|
| GET | `/health` | Health check | — |
| POST | `/predict` | Predict house price | JSON with 8 features (see below) |

**`/predict` request body fields:**

| Field | Type | Description |
|---|---|---|
| `MedInc` | float | Median income in the block group |
| `HouseAge` | float | Median age of houses in the block group |
| `AveRooms` | float | Average number of rooms per household |
| `AveBedrms` | float | Average number of bedrooms per household |
| `Population` | float | Block group population |
| `AveOccup` | float | Average number of household members |
| `Latitude` | float | Block group latitude |
| `Longitude` | float | Block group longitude |
