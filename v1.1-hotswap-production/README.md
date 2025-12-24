# RTSP → Kafka Producer (v1.1 – Hot-Swappable, Production-Ready)

## Overview

This folder contains **v1.1 of the RTSP → Kafka producer**, representing the **production-hardened evolution** of the original native script and its v1.0 containerized form.

v1.1 focuses on **operational resilience**, **live configurability**, and **safe long-running behavior** without changing the core ingestion logic.

This version is intended for **real production environments**.

---

## Why v1.1 Exists

While v1.0 successfully stabilized the runtime through containerization, several operational gaps remained:

* Configuration changes required container rebuilds
* Kafka startup ordering could cause crash loops
* No safe way to tune or update settings during runtime
* Operational friction during live production changes

v1.1 was introduced to solve these problems while keeping the system simple and observable.

---

## What v1.1 Solves

v1.1 introduces the following capabilities:

* Externalized configuration using YAML
* Host-mounted configuration directory
* Runtime detection of configuration changes
* Internal pipeline restart without container restart
* Retry-safe Kafka startup
* Deterministic and observable operational behavior

This makes the producer suitable for **long-running, unattended execution**.

---

## Folder Structure

```
v1.1-hotswap-production/
├── producer.py
├── requirements.txt
├── config.yaml (Incase need to rebuild the image with preloaded Config)
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## File Responsibilities

### `producer.py`

* RTSP → Kafka producer with:

  * FFmpeg auto-restart
  * Retry-safe Kafka connection
  * Runtime configuration reload
* Watches configuration file for changes
* Restarts FFmpeg and Kafka producer internally
* Container process remains alive

### `requirements.txt`

* Python dependencies required at runtime
* Installed during Docker image build

### `config.yaml.example`

* Safe public configuration template
* Contains all tunable runtime parameters
* Must be copied and customized by the user
* No sensitive values included

### `Dockerfile`

* Builds a minimal, self-contained image
* Installs FFmpeg and system libraries
* Copies a default config for fallback
* Runs `producer.py` directly (no entrypoint scripts)

### `docker-compose.yml`

* Runs the producer container
* Binds host configuration directory
* Enables hot-swap behavior
* Simplifies deployment and restarts

---

## Architecture

```
RTSP Camera
    ↓
FFmpeg (pipe)
    ↓
OpenCV (JPEG encoding)
    ↓
Kafka Producer (retry-safe)
    ↓
Kafka Topic
```

---

## Configuration

### Create Configuration Directory

```bash
mkdir -p config
cp config.yaml config/config.yaml
```

### Example Configuration

```yaml
rtsp:
  url: "rtsp://user:password@camera-ip:554/Streaming/channels/101"
  width: 640
  height: 480
  transport: "tcp"

kafka:
  brokers: "localhost:9092"
  topic: "camera-stream"
  acks: 0
  linger_ms: 5

encoding:
  jpeg_quality: 95

runtime:
  frame_timeout_sec: 5.0
  restart_delay_sec: 2
```

---

## How to Run

### Build the Image

```bash
docker build -t rtsp-kafka-producer:v1.1 .
```

### Start Using Docker Compose

```bash
docker compose up
```

### View Logs

```bash
docker compose logs -f
```

---

## Hot-Swap Behavior

When `config.yaml` is modified at runtime:

1. File change is detected
2. FFmpeg process is stopped
3. Kafka producer is closed
4. Updated configuration is loaded
5. Pipeline resumes with new settings

The **container itself does not restart**.

Typical downtime is limited to a few seconds.

---

## How to Modify and Rebuild

### Runtime Tuning (No Rebuild)

Modify:

* RTSP URL
* Kafka brokers or topic
* Resolution or encoding parameters
* Timeouts and restart delays

Edit `config.yaml` only.

### Logic or Dependency Changes

To modify:

* Python logic
* Kafka behavior
* FFmpeg options
* Python dependencies

You must rebuild the image:

```bash
docker build -t rtsp-kafka-producer:v1.1 .
```

---

## Kafka Considerations

* Kafka is treated as external infrastructure
* High-FPS JPEG ingestion can saturate brokers
* Frame drops under sustained load are expected
* This producer prioritizes liveness over delivery guarantees

Kafka is used as an ingestion buffer, not a media transport.

---

## Known Limitations

* No guaranteed frame delivery
* Not suitable for media playback
* No consumer implementation included
* Throughput depends on Kafka broker capacity

---

## When to Use v1.1

Use v1.1 when you need:

* Live configuration changes without downtime
* Stable long-running ingestion services
* Safe Kafka startup handling
* Production-ready operational behavior

This is the **recommended version** for real deployments.

---

## Relationship to v1.0

v1.1 builds directly on v1.0 and preserves:

* The same ingestion logic
* The same FFmpeg and OpenCV pipeline
* The same Kafka publishing model

The difference lies in **operational maturity**, not logic changes.

---

If you need a minimal baseline, refer to **v1.0**.
If you need production-grade behavior, use **v1.1**.

---

