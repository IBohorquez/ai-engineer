FROM ollama/ollama:latest

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV OLLAMA_HOST=0.0.0.0:11434
ENV OLLAMA_MODELS=/app/models
ENV OLLAMA_MODEL=llama3.2:1b
ENV PORT=8080
ENV VIRTUAL_ENV=/opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-venv \
    python3-pip \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python3 -m venv ${VIRTUAL_ENV}
RUN ${VIRTUAL_ENV}/bin/pip install --upgrade pip setuptools wheel
RUN ${VIRTUAL_ENV}/bin/pip install -r requirements.txt

COPY app.py .

RUN mkdir -p /app/models

# Pull the model into the image during build
RUN bash -c "ollama serve & \
    sleep 8 && \
    ollama pull ${OLLAMA_MODEL} && \
    pkill ollama"

EXPOSE 8080

# Important: override the base image entrypoint
ENTRYPOINT []

CMD ["bash", "-c", "ollama serve & /opt/venv/bin/uvicorn app:app --host 0.0.0.0 --port ${PORT}"]
