from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL_PATH = Path("model.joblib")

app = FastAPI(
    title="House Price Prediction API",
    version="1.0.0",
    description="Simple FastAPI app for serving a scikit-learn house price model."
)

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model file not found: {MODEL_PATH.resolve()}")

model = joblib.load(MODEL_PATH)


class HouseFeatures(BaseModel):
    MedInc: float
    HouseAge: float
    AveRooms: float
    AveBedrms: float
    Population: float
    AveOccup: float
    Latitude: float
    Longitude: float


@app.get("/")
def root():
    return {
        "message": "House Price Prediction API is running"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_loaded": True,
        "model_path": str(MODEL_PATH)
    }


@app.post("/predict")
def predict(features: HouseFeatures):
    try:
        input_df = pd.DataFrame([features.model_dump()])
        prediction = model.predict(input_df)[0]

        return {
            "prediction": float(prediction)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
