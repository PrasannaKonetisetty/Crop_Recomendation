"""FastAPI application and REST endpoints."""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from . import models
from .database import Base, engine, get_db
from .schemas import CropInput, HistoryItem, RecommendationResponse

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "artifacts" / "crop_model.joblib"
METRICS_PATH = ROOT / "artifacts" / "model_metrics.json"
STATIC_PATH = ROOT / "frontend"

app = FastAPI(
    title="Smart Crop Recommendation API",
    description="Crop recommendation using soil nutrient and climate parameters.",
    version="1.1.0",
)

# Importing models before create_all registers Recommendation metadata.
Base.metadata.create_all(bind=engine)
app.mount("/static", StaticFiles(directory=str(STATIC_PATH)), name="static")


@lru_cache(maxsize=1)
def get_model():
    """Load the trained model once and reuse it for subsequent predictions."""
    if not MODEL_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Trained model not found. Run: python train_model.py",
        )
    try:
        return joblib.load(MODEL_PATH)
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Could not load model: {exc}"
        ) from exc


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_PATH / "index.html")


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    """Check model-file availability and live PostgreSQL connectivity."""
    database_connected = False
    try:
        db.execute(text("SELECT 1"))
        database_connected = True
    except Exception:
        db.rollback()

    return {
        "status": "ok" if database_connected else "degraded",
        "model_ready": MODEL_PATH.exists(),
        "database_connected": database_connected,
    }


@app.post("/api/predict", response_model=RecommendationResponse)
def predict(payload: CropInput, db: Session = Depends(get_db)):
    model = get_model()

    # Keep the feature names and order identical to train_model.py.
    row = pd.DataFrame([{
        "n": payload.N,
        "p": payload.P,
        "k": payload.K,
        "temperature": payload.temperature,
        "humidity": payload.humidity,
        "ph": payload.ph,
        "rainfall": payload.rainfall,
    }])

    try:
        crop = str(model.predict(row)[0])
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Prediction failed: {exc}"
        ) from exc

    record = models.Recommendation(
        nitrogen=payload.N,
        phosphorus=payload.P,
        potassium=payload.K,
        temperature=payload.temperature,
        humidity=payload.humidity,
        ph=payload.ph,
        rainfall=payload.rainfall,
        predicted_crop=crop,
    )

    try:
        db.add(record)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Prediction succeeded, but saving history failed. Check PostgreSQL.",
        ) from exc

    return {
        "predicted_crop": crop,
        "message": (
            f"The model recommends {crop}. Validate this result "
            "with local agronomic guidance."
        ),
    }


@app.get("/api/history", response_model=list[HistoryItem])
def history(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Return history newest-first. No automatic age-based deletion is applied."""
    return (
        db.query(models.Recommendation)
        .order_by(
            models.Recommendation.created_at.desc(),
            models.Recommendation.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )


@app.get("/api/history/count")
def history_count(db: Session = Depends(get_db)):
    """Return the total number of saved recommendation records."""
    return {"total_records": db.query(models.Recommendation).count()}


@app.get("/api/metrics")
def metrics():
    if not METRICS_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="Metrics not found. Run train_model.py first.",
        )
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
