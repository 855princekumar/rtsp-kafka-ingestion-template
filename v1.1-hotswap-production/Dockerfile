FROM python:3.11-slim

# -------------------------------
# Application code lives here
# -------------------------------
WORKDIR /app

# -------------------------------
# System dependencies
# -------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# -------------------------------
# Python dependencies
# -------------------------------
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# -------------------------------
# Application source
# -------------------------------
COPY producer.py /app/

# -------------------------------
# Default config (read-only inside image)
# Used only if /config/config.yaml is missing
# -------------------------------
COPY config.yaml /app/config.yaml.default

# -------------------------------
# Runtime
# -------------------------------
CMD ["python", "/app/producer.py"]
