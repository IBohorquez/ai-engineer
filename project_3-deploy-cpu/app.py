import io
import os
from typing import List

import numpy as np
import torch
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from PIL import Image

from segment_anything import SamAutomaticMaskGenerator, sam_model_registry


APP_TITLE = "Segment Anything API - CPU"
MODEL_TYPE = os.getenv("MODEL_TYPE", "vit_b")
MODEL_PATH = os.getenv("MODEL_PATH", "/app/models/sam_vit_b_01ec64.pth")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

app = FastAPI(title=APP_TITLE)


def load_image_from_bytes(file_bytes: bytes) -> np.ndarray:
    try:
        image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        return np.array(image)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {exc}") from exc


def build_overlay(image_rgb: np.ndarray, masks: List[dict], alpha: float = 0.45) -> Image.Image:
    base = image_rgb.astype(np.float32).copy()

    masks = sorted(masks, key=lambda x: x.get("area", 0), reverse=True)
    rng = np.random.default_rng(seed=42)

    for ann in masks:
        seg = ann["segmentation"]
        color = rng.integers(0, 256, size=3, dtype=np.uint8)
        base[seg] = (1 - alpha) * base[seg] + alpha * color

    base = np.clip(base, 0, 255).astype(np.uint8)
    return Image.fromarray(base)


@app.on_event("startup")
def startup_event():
    if not os.path.exists(MODEL_PATH):
        raise RuntimeError(f"Model checkpoint not found at: {MODEL_PATH}")

    print(f"Starting app with device: {DEVICE}")

    sam = sam_model_registry[MODEL_TYPE](checkpoint=MODEL_PATH)
    sam.to(device=DEVICE)

    mask_generator = SamAutomaticMaskGenerator(
        model=sam,
        points_per_side=16,
        pred_iou_thresh=0.86,
        stability_score_thresh=0.92,
        crop_n_layers=1,
        crop_n_points_downscale_factor=2,
        min_mask_region_area=100,
    )

    app.state.mask_generator = mask_generator


@app.get("/")
def root():
    return {
        "message": "Segment Anything API is running",
        "model_type": MODEL_TYPE,
        "device": DEVICE,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/segment")
async def segment_image(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    file_bytes = await file.read()
    image_rgb = load_image_from_bytes(file_bytes)

    try:
        masks = app.state.mask_generator.generate(image_rgb)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Segmentation failed: {exc}") from exc

    result_image = build_overlay(image_rgb, masks)

    output = io.BytesIO()
    result_image.save(output, format="PNG")
    output.seek(0)

    headers = {"X-Num-Masks": str(len(masks))}
    return StreamingResponse(output, media_type="image/png", headers=headers)


@app.post("/segment-info")
async def segment_info(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    file_bytes = await file.read()
    image_rgb = load_image_from_bytes(file_bytes)

    try:
        masks = app.state.mask_generator.generate(image_rgb)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Segmentation failed: {exc}") from exc

    summary = [
        {
            "area": int(m["area"]),
            "bbox": [float(v) for v in m["bbox"]],
            "predicted_iou": float(m["predicted_iou"]),
            "stability_score": float(m["stability_score"]),
        }
        for m in masks[:20]
    ]

    return JSONResponse(
        {
            "model_type": MODEL_TYPE,
            "device": DEVICE,
            "num_masks": len(masks),
            "masks_preview": summary,
        }
    )
