import io
import os
from typing import Any, Dict, List

import numpy as np
import torch
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from PIL import Image
from ultralytics import YOLO


APP_TITLE = "YOLO Instance Segmentation API - GPU"
MODEL_PATH = os.getenv("MODEL_PATH", "/app/models/yolo11n-seg.pt")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

app = FastAPI(title=APP_TITLE)


def load_image(file_bytes: bytes) -> Image.Image:
    try:
        return Image.open(io.BytesIO(file_bytes)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image: {exc}") from exc


@app.on_event("startup")
def startup_event():
    if not os.path.exists(MODEL_PATH):
        raise RuntimeError(f"Model not found: {MODEL_PATH}")

    print(f"Loading YOLO model from {MODEL_PATH}")
    print(f"Using device: {DEVICE}")

    app.state.model = YOLO(MODEL_PATH)


@app.get("/")
def root() -> Dict[str, Any]:
    return {
        "message": "YOLO instance segmentation API is running",
        "model_path": MODEL_PATH,
        "device": DEVICE,
    }


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/segment")
async def segment_image(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    file_bytes = await file.read()
    image = load_image(file_bytes)

    try:
        results = app.state.model.predict(
            source=image,
            device=DEVICE,
            conf=0.25,
            imgsz=640,
            verbose=False,
        )

        plotted = results[0].plot()
        plotted_rgb = Image.fromarray(plotted[..., ::-1])

        output = io.BytesIO()
        plotted_rgb.save(output, format="PNG")
        output.seek(0)

        return StreamingResponse(output, media_type="image/png")

    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Segmentation failed: {exc}") from exc


@app.post("/segment-info")
async def segment_info(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    file_bytes = await file.read()
    image = load_image(file_bytes)

    try:
        results = app.state.model.predict(
            source=image,
            device=DEVICE,
            conf=0.25,
            imgsz=640,
            verbose=False,
        )

        result = results[0]
        objects: List[Dict[str, Any]] = []

        names = result.names

        if result.boxes is not None:
            boxes = result.boxes

            for i in range(len(boxes)):
                cls_id = int(boxes.cls[i].item())
                conf = float(boxes.conf[i].item())
                xyxy = boxes.xyxy[i].tolist()

                objects.append(
                    {
                        "class_id": cls_id,
                        "class_name": names.get(cls_id, str(cls_id)),
                        "confidence": conf,
                        "bbox_xyxy": [float(v) for v in xyxy],
                    }
                )

        return JSONResponse(
            {
                "device": DEVICE,
                "num_objects": len(objects),
                "objects": objects,
                "has_masks": result.masks is not None,
            }
        )

    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Segmentation failed: {exc}") from exc
