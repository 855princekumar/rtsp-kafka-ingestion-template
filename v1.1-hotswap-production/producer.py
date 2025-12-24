import subprocess
import cv2
import numpy as np
from kafka import KafkaProducer
import time
import logging
import struct
import select
import sys
import yaml
import os
import shutil

CONFIG_PATH = "/config/config.yaml"
DEFAULT_CONFIG_PATH = "/app/config.yaml.default"

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)

def load_config():
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)

def ensure_config():
    if not os.path.exists(CONFIG_PATH):
        logging.warning("Config not found, creating default config.yaml")
        shutil.copy(DEFAULT_CONFIG_PATH, CONFIG_PATH)

def start_ffmpeg(cfg):
    cmd = [
        "ffmpeg",
        "-rtsp_transport", cfg["rtsp"]["transport"],
        "-i", cfg["rtsp"]["url"],
        "-vf", f'scale={cfg["rtsp"]["width"]}:{cfg["rtsp"]["height"]}',
        "-f", "image2pipe",
        "-pix_fmt", "bgr24",
        "-vcodec", "rawvideo",
        "-loglevel", "quiet",
        "-"
    ]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=10**8)

# 🔴 FIX: make Kafka producer creation retry-safe
def create_producer(cfg):
    while True:
        try:
            logging.info("Connecting to Kafka brokers...")
            producer = KafkaProducer(
                bootstrap_servers=cfg["kafka"]["brokers"],
                acks=cfg["kafka"]["acks"],
                linger_ms=cfg["kafka"]["linger_ms"],
                value_serializer=lambda v: v,
                api_version_auto_timeout_ms=5000
            )
            logging.info("Kafka producer connected")
            return producer
        except Exception as e:
            logging.error(f"Kafka not available yet: {e}")
            time.sleep(2)

def run():
    ensure_config()
    cfg = load_config()
    last_mtime = os.path.getmtime(CONFIG_PATH)

    producer = create_producer(cfg)
    pipe = start_ffmpeg(cfg)

    frame_size = cfg["rtsp"]["width"] * cfg["rtsp"]["height"] * 3
    frame_count = 0
    start_time = time.time()

    while True:
        # Hot config reload
        if os.path.getmtime(CONFIG_PATH) != last_mtime:
            logging.info("Config change detected, restarting pipeline...")
            pipe.terminate()
            producer.close()
            time.sleep(cfg["runtime"]["restart_delay_sec"])
            cfg = load_config()
            producer = create_producer(cfg)
            pipe = start_ffmpeg(cfg)
            frame_size = cfg["rtsp"]["width"] * cfg["rtsp"]["height"] * 3
            last_mtime = os.path.getmtime(CONFIG_PATH)

        rlist, _, _ = select.select(
            [pipe.stdout], [], [], cfg["runtime"]["frame_timeout_sec"]
        )

        if not rlist:
            logging.warning("No frame received, restarting FFmpeg...")
            pipe.terminate()
            time.sleep(cfg["runtime"]["restart_delay_sec"])
            pipe = start_ffmpeg(cfg)
            continue

        raw = pipe.stdout.read(frame_size)
        if len(raw) != frame_size:
            logging.warning("Incomplete frame, restarting FFmpeg...")
            pipe.terminate()
            time.sleep(cfg["runtime"]["restart_delay_sec"])
            pipe = start_ffmpeg(cfg)
            continue

        frame = np.frombuffer(raw, np.uint8).reshape(
            cfg["rtsp"]["height"],
            cfg["rtsp"]["width"],
            3
        )

        ok, jpeg = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, cfg["encoding"]["jpeg_quality"]]
        )
        if not ok:
            continue

        payload = struct.pack(">d", time.time()) + jpeg.tobytes()
        producer.send(
            cfg["kafka"]["topic"],
            value=payload
        )

        frame_count += 1
        if frame_count % 30 == 0:
            fps = frame_count / (time.time() - start_time)
            logging.info(f"Frames: {frame_count}, Avg FPS: {fps:.2f}")

if __name__ == "__main__":
    run()
