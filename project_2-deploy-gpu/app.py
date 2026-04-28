import os
import time
from typing import Any, Dict

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

APP_TITLE = "Ollama FastAPI - GPU"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")

app = FastAPI(title=APP_TITLE)


class PromptRequest(BaseModel):
    prompt: str
    stream: bool = False


def wait_for_ollama(timeout_seconds: int = 120) -> None:
    start = time.time()
    tags_url = f"{OLLAMA_URL}/api/tags"

    while time.time() - start < timeout_seconds:
        try:
            response = requests.get(tags_url, timeout=5)
            if response.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(2)

    raise RuntimeError("Ollama server did not become ready in time.")


@app.on_event("startup")
def startup_event() -> None:
    wait_for_ollama()


@app.get("/")
def root() -> Dict[str, Any]:
    return {
        "message": "Ollama FastAPI service is running",
        "model": OLLAMA_MODEL
    }


@app.get("/health")
def health() -> Dict[str, str]:
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
        response.raise_for_status()
        return {"status": "ok"}
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail=f"Ollama not ready: {exc}") from exc


@app.post("/generate")
def generate_text(payload: PromptRequest) -> Dict[str, Any]:
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": payload.prompt,
                "stream": payload.stream
            },
            timeout=600
        )
        response.raise_for_status()
        data = response.json()
        return {
            "model": data.get("model", OLLAMA_MODEL),
            "response": data.get("response", ""),
            "done": data.get("done", False),
        }
    except requests.RequestException as exc:
        raise HTTPException(status_code=500, detail=f"Generation failed: {exc}") from exc
