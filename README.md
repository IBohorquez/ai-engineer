# AI Engineer Projects

This repository contains 4 production AI deployment projects, each demonstrating a different pattern for packaging and serving AI/ML models using Docker and Google Cloud Run. The projects cover classical ML inference, large language model serving, and computer vision segmentation — all built with FastAPI and deployable both locally and on GCP with a single set of commands.

> **Note:** Wherever you see `[YOUR_PROJECT_ID]`, replace it with your actual GCP project ID. Wherever you see `[YOUR_GITHUB_USERNAME]`, replace it with your GitHub username.

---

## Summary

| Project | Description | Tech Stack | Folder(s) |
|---|---|---|---|
| 1 — Scikit-learn Regression API | Train a linear regression model on the California Housing dataset and serve predictions via REST API | Python, scikit-learn, FastAPI, Docker, Cloud Run | `project_1-train/`, `project_1-deploy/` |
| 2 — Ollama LLM API | Package `llama3.2:1b` inside a Docker image and serve text generation via REST API; CPU and GPU variants | Ollama, FastAPI, Docker, Cloud Run | `project_2-deploy-cpu/`, `project_2-deploy-gpu/` |
| 3 — Segment Anything Model API | Deploy Meta's SAM (`vit_b`) for automatic image segmentation; returns a colour-overlaid PNG; CPU and GPU variants | SAM (Meta), PyTorch, FastAPI, Docker, Cloud Run | `project_3-deploy-cpu/`, `project_3-deploy-gpu/` |
| 4 — YOLO Segmentation API | Deploy `yolo11n-seg` for instance segmentation; returns annotated PNG or detection JSON; CPU and GPU variants | YOLO (Ultralytics), FastAPI, Docker, Cloud Run | `project_4-deploy-cpu/`, `project_4-deploy-gpu/` |

---

## Requirements

- **Docker** — to build and run all images locally
- **Google Cloud SDK** (`gcloud`) — only needed for Cloud Run deployment
- **GCP project** with the following APIs enabled:
  - Artifact Registry API
  - Cloud Build API
  - Cloud Run API
- **GPU projects (Projects 2, 3 & 4 GPU variants):**
  - Local: a CUDA-compatible GPU with [nvidia-container-toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) installed
  - Cloud Run: GPU quota must be requested in `us-east4`; instance type `nvidia-l4`

---

## Getting started

```bash
git clone https://github.com/[YOUR_GITHUB_USERNAME]/ai-engineer.git
cd ai-engineer
```

All commands in the project READMEs are run from inside the `ai-engineer/` root directory.

---

## Projects

### Project 1 — Scikit-learn Regression API

Two-image pipeline: a training container fetches the California Housing dataset (built into scikit-learn, no download needed), fits a `LinearRegression` model, and writes `model.joblib` to the host via a volume mount. The inference container copies that artifact in at build time and serves predictions via a FastAPI endpoint. This demonstrates a clean **train → save → deploy** separation where training and inference have independent Docker images and dependency sets.

- Training: [`project_1-train/`](./project_1-train/)
- Inference API: [`project_1-deploy/`](./project_1-deploy/)

---

### Project 2 — Ollama LLM API (CPU and GPU)

Packages the `llama3.2:1b` model directly inside the Docker image at build time using `ollama pull`, so there is no model download at container startup. A FastAPI app wraps the Ollama HTTP server and exposes a `/generate` endpoint. The CPU variant runs on any machine; the GPU variant uses `--gpus all` at runtime and is deployed to a Cloud Run instance with an NVIDIA L4 GPU.

- CPU variant: [`project_2-deploy-cpu/`](./project_2-deploy-cpu/)
- GPU variant: [`project_2-deploy-gpu/`](./project_2-deploy-gpu/)

---

### Project 3 — Segment Anything Model API (CPU and GPU)

Downloads Meta's SAM `vit_b` weights from `dl.fbaipublicfiles.com` at build time and bakes them into the image. The FastAPI app loads the model on startup and runs `SamAutomaticMaskGenerator` to segment any uploaded image, returning a colour-overlaid PNG. The demonstrated use case is melanoma image segmentation. The GPU variant installs CUDA-enabled PyTorch (`cu128`) and automatically uses the GPU when available.

- CPU variant: [`project_3-deploy-cpu/`](./project_3-deploy-cpu/)
- GPU variant: [`project_3-deploy-gpu/`](./project_3-deploy-gpu/)

---

### Project 4 — YOLO Segmentation API (CPU and GPU)

Downloads `yolo11n-seg` weights at build time and serves two endpoints: `/segment` returns an annotated PNG with coloured instance masks drawn over each detected object, and `/segment-info` returns a JSON payload with class name, confidence score, and bounding box for every detected object. The demonstrated use case is people segmentation in street scenes. The GPU variant uses `pytorch/pytorch:2.7.0-cuda12.8-cudnn9-runtime` as its base image and auto-detects the GPU at runtime.

- CPU variant: [`project_4-deploy-cpu/`](./project_4-deploy-cpu/)
- GPU variant: [`project_4-deploy-gpu/`](./project_4-deploy-gpu/)
