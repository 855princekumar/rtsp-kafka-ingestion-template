import subprocess
import cv2
import numpy as np
from kafka import KafkaProducer
import time
import logging
import struct
import select  # For non-blocking pipe read
import sys

# === CONFIGURATION ===
RTSP_URL = "rtsp://user:password@camera-ip:554/Streaming/channels/101"
KAFKA_BROKER ='localhost:9092'
TOPIC_NAME = 'camera-stream'
WIDTH = 640
HEIGHT = 480
JPEG_QUALITY = 95
FRAME_TIMEOUT_SEC = 5.0  # Timeout for FFmpeg read
RESTART_DELAY_SEC = 2  # Small delay before FFmpeg restart

# === LOGGING ===
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

# === FUNCTIONS ===
def start_ffmpeg_pipe():
    logging.info("Starting FFmpeg stream...")
    ffmpeg_cmd = [
        'ffmpeg',
        '-rtsp_transport', 'tcp',
        '-i', RTSP_URL,
        '-vf', f'scale={WIDTH}:{HEIGHT}',
        '-f', 'image2pipe',
        '-pix_fmt', 'bgr24',
        '-vcodec', 'rawvideo',
        '-loglevel', 'quiet',
        '-'
    ]
    return subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, bufsize=10**8)

def create_kafka_producer():
    return KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        acks=0,
        linger_ms=5,
        value_serializer=lambda v: v
    )

# === MAIN PRODUCER LOOP ===
def run_producer():
    producer = create_kafka_producer()
    frame_size = WIDTH * HEIGHT * 3
    frame_count = 0
    start_time = time.time()

    pipe = start_ffmpeg_pipe()

    try:
        while True:
            rlist, _, _ = select.select([pipe.stdout], [], [], FRAME_TIMEOUT_SEC)
            if not rlist:
                logging.warning("⚠️ No frame received from FFmpeg in 5 seconds. Restarting FFmpeg...")
                pipe.terminate()
                time.sleep(RESTART_DELAY_SEC)
                pipe = start_ffmpeg_pipe()
                continue

            raw_image = pipe.stdout.read(frame_size)
            if len(raw_image) != frame_size:
                logging.warning("⚠️ Incomplete frame or stream ended. Restarting FFmpeg...")
                pipe.terminate()
                time.sleep(RESTART_DELAY_SEC)
                pipe = start_ffmpeg_pipe()
                continue

            # Convert and encode
            frame = np.frombuffer(raw_image, dtype=np.uint8).reshape((HEIGHT, WIDTH, 3))
            ret, jpeg = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY])
            if not ret:
                logging.warning("⚠️ JPEG encoding failed")
                continue

            # Timestamp + Payload
            timestamp = time.time()
            payload = struct.pack('>d', timestamp) + jpeg.tobytes()

            # Send to Kafka
            future = producer.send(
                TOPIC_NAME,
                key=str(frame_count).encode('utf-8'),
                value=payload
            )
            future.add_errback(lambda exc: logging.error(f"❌ Kafka send failed: {exc}"))

            # Progress log
            frame_count += 1
            if frame_count % 30 == 0:
                elapsed = time.time() - start_time
                fps = frame_count / elapsed
                logging.info(f"✅ Frames sent: {frame_count} | Avg FPS: {fps:.2f}")

    except KeyboardInterrupt:
        logging.info("🛑 Interrupted by user")

    finally:
        logging.info("🔻 Shutting down producer...")
        pipe.terminate()
        producer.close()

# === ENTRY POINT ===
if __name__ == "__main__":
    run_producer()