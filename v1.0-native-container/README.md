# RTSP → Kafka Producer (v1.0 – Native Script Containerized)

## Overview

This folder contains **v1.0 of the RTSP → Kafka producer**, representing the **first successful containerization** of an originally native Python script.

The primary goal of v1.0 was **environment isolation and stability**, not feature expansion.

This version answers one critical question:

> Can containerization alone stabilize a fragile but functionally correct RTSP → Kafka producer?

---

## Why v1.0 Exists

Before containerization, the producer was running **natively on a tower machine** and suffered from:

* Dependency conflicts (FFmpeg, OpenCV, Python)
* Random crashes and restarts
* Environment drift across machines
* Manual recovery during failures
* Difficulty migrating to rack servers

The logic itself worked, but the **runtime environment did not**.

v1.0 was introduced to **freeze the runtime**, isolate dependencies, and make behavior predictable.

---

## What v1.0 Solves

v1.0 successfully:

* Isolates all runtime dependencies inside a Docker image
* Eliminates host-level dependency conflicts
* Makes restarts deterministic
* Allows the producer to run headless
* Enables migration from a tower machine to rack / cluster servers
* Preserves original runtime behavior without refactoring logic

This version proved that **most failures were operational, not code-related**.

---

## What v1.0 Does NOT Solve

v1.0 intentionally does **not** address:

* Runtime configuration changes
* Hot reload of RTSP or Kafka settings
* Kafka startup race conditions
* Live tuning without rebuild
* Production hardening for long-running services

These limitations are addressed in **v1.1**.

---

## Folder Structure

```
v1.0-native-container/
├── producer.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## File Responsibilities

### `producer.py`

* Original RTSP → Kafka producer logic
* Uses FFmpeg via pipe for frame capture
* Encodes frames using OpenCV
* Publishes JPEG frames to Kafka
* All configuration values are **hardcoded**

### `requirements.txt`

* Python dependencies required by the producer
* Installed during Docker image build

### `Dockerfile`

* Builds a minimal Python-based image
* Installs FFmpeg and required system libraries
* Installs Python dependencies
* Copies and runs `producer.py`

### `docker-compose.yml`

* Runs the producer container
* Provides network access to Kafka
* No volume mounts
* Configuration changes require rebuild

---

## Architecture

```
RTSP Camera
    ↓
FFmpeg (pipe)
    ↓
OpenCV (JPEG encoding)
    ↓
Kafka Producer
    ↓
Kafka Topic
```

---

## How to Run

### Build the image

```bash
docker build -t rtsp-kafka-producer:v1.0 .
```

### Run using Docker Compose

```bash
docker compose up
```

### View logs

```bash
docker compose logs -f
```

---

## How to Modify Configuration

In v1.0, configuration changes require **code modification and rebuild**.

To change:

* RTSP URL
* Kafka brokers
* Topic name
* Resolution
* JPEG quality

You must:

1. Edit `producer.py`
2. Rebuild the image
3. Restart the container

This limitation is **intentional** in v1.0 and serves as the motivation for v1.1.

---

## Known Limitations

* No hot configuration reload
* Kafka startup timing can cause restarts
* Any change requires rebuild
* Not ideal for live production tuning

---

## When to Use v1.0

Use v1.0 if you need:

* A minimal containerized RTSP producer
* A stable baseline for comparison
* A learning reference for containerization
* A starting point for further hardening

For production-grade usage, refer to **v1.1**.

---

## Relationship to v1.1

v1.0 is intentionally preserved to show:

* What containerization alone solves
* Where it falls short
* Why hot-swappable configuration and retry-safe startup were required

v1.1 builds directly on top of this version without rewriting core logic.

---

