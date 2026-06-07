import json
import os
import subprocess
import threading
import time
from queue import Empty, Queue

import cv2
import numpy as np
from ultralytics import YOLO

FFMPEG_PATH = r"C:\ffmpeg\bin\ffmpeg.exe"
RTSP_URL = "rtsp://admin:P%40ssw0rd@10.147.31.239:554/"
MODEL_PATH = "yolov8n.pt"
ROI_PATH = "roi.json"
SAVE_DIR = "intrusion_snapshots"

CONFIDENCE_THRESHOLD = 0.5
PROCESS_WIDTH = 416
PROCESS_HEIGHT = 234
DISPLAY_WIDTH = 800
INFERENCE_EVERY_N_FRAMES = 6
MAX_DISPLAY_FPS = 10
ALERT_COOLDOWN = 8


class FFmpegCapture:
    def __init__(self, rtsp_url: str, width: int, height: int):
        self.rtsp_url = rtsp_url
        self.width = width
        self.height = height
        self.frame_size = width * height * 3
        self.frame_queue = Queue(maxsize=2)
        self.running = False
        self.process = None
        self.thread = None

    def _reader(self):
        while self.running:
            try:
                cmd = [
                    FFMPEG_PATH,
                    "-rtsp_transport",
                    "tcp",
                    "-i",
                    self.rtsp_url,
                    "-vf",
                    f"scale={self.width}:{self.height}",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "bgr24",
                    "-an",
                    "-vsync",
                    "0",
                    "-fflags",
                    "nobuffer",
                    "-flags",
                    "low_delay",
                    "pipe:1",
                ]

                self.process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    bufsize=10**7,
                )

                while self.running:
                    raw = self.process.stdout.read(self.frame_size)
                    if len(raw) != self.frame_size:
                        break

                    frame = np.frombuffer(raw, np.uint8).reshape((self.height, self.width, 3)).copy()
                    if self.frame_queue.full():
                        try:
                            self.frame_queue.get_nowait()
                        except Empty:
                            pass
                    self.frame_queue.put(frame)

            except Exception as exc:  # noqa: BLE001
                print(f"FFmpeg error: {exc}")
            finally:
                if self.process:
                    self.process.terminate()
                    self.process = None
            time.sleep(1)

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._reader, daemon=True)
        self.thread.start()
        return self

    def get_frame(self):
        try:
            return self.frame_queue.get(timeout=0.05)
        except Empty:
            return None

    def stop(self):
        self.running = False
        if self.process:
            self.process.terminate()


def load_roi(path: str):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
    points = np.array(data["roi"], dtype=np.float32)
    rw = float(data["resolution"]["width"])
    rh = float(data["resolution"]["height"])
    sx = PROCESS_WIDTH / rw
    sy = PROCESS_HEIGHT / rh
    points[:, 0] *= sx
    points[:, 1] *= sy
    return points.astype(np.int32)


def draw_alert(frame, roi_points_scaled, intrusion_detected):
    h, w = frame.shape[:2]
    overlay = frame.copy()
    roi_color = (0, 0, 255) if intrusion_detected else (0, 255, 0)
    cv2.fillPoly(overlay, [roi_points_scaled], roi_color)
    cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
    cv2.polylines(frame, [roi_points_scaled], True, roi_color, 2)

    if intrusion_detected:
        text = "ALERT: Intrusion Detected"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
        y = int(np.mean(roi_points_scaled[:, 1]))
        x1 = max(4, int((w - tw) / 2) - 12)
        y1 = max(4, y - 14)
        x2 = min(w - 4, x1 + tw + 24)
        y2 = min(h - 4, y1 + th + 16)
        banner = frame.copy()
        cv2.rectangle(banner, (x1, y1), (x2, y2), (0, 0, 255), -1)
        cv2.addWeighted(banner, 0.85, frame, 0.15, 0, frame)
        cv2.putText(frame, text, (x1 + 12, y1 + th + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)


def main() -> None:
    if not os.path.exists(FFMPEG_PATH):
        print(f"FFmpeg not found: {FFMPEG_PATH}")
        return

    roi_points_scaled = load_roi(ROI_PATH)
    if roi_points_scaled is None:
        print(f"ROI file not found: {ROI_PATH}")
        return

    os.makedirs(SAVE_DIR, exist_ok=True)
    cv2.setNumThreads(1)

    print("Loading model...")
    model = YOLO(MODEL_PATH)
    print(
        f"Running intrusion detection. CPU mode: infer every {INFERENCE_EVERY_N_FRAMES} frames, "
        f"process {PROCESS_WIDTH}x{PROCESS_HEIGHT}, max display {MAX_DISPLAY_FPS} FPS"
    )

    capture = FFmpegCapture(RTSP_URL, PROCESS_WIDTH, PROCESS_HEIGHT).start()
    time.sleep(3)

    frame_id = 0
    last_alert_time = 0.0
    last_boxes = []
    last_intrusion = False
    last_show_time = 0.0

    try:
        while True:
            frame = capture.get_frame()
            if frame is None:
                time.sleep(0.01)
                continue

            frame_id += 1

            if frame_id % INFERENCE_EVERY_N_FRAMES == 0:
                intrusion_detected = False
                boxes = []
                results = model(frame, classes=[0], conf=CONFIDENCE_THRESHOLD, imgsz=416, verbose=False)

                for result in results:
                    if result.boxes is None:
                        continue
                    for box in result.boxes:
                        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                        conf = float(box.conf[0])
                        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                        inside = cv2.pointPolygonTest(roi_points_scaled, (float(cx), float(cy)), False) >= 0
                        if inside:
                            intrusion_detected = True
                        boxes.append((x1, y1, x2, y2, cx, cy, conf, inside))

                last_boxes = boxes
                last_intrusion = intrusion_detected

            for x1, y1, x2, y2, cx, cy, conf, inside in last_boxes:
                if inside:
                    color = (0, 0, 255)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.circle(frame, (cx, cy), 3, color, -1)
                    cv2.putText(frame, f"P {conf:.2f}", (x1, max(15, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)

            draw_alert(frame, roi_points_scaled, last_intrusion)

            if last_intrusion and time.time() - last_alert_time > ALERT_COOLDOWN:
                filename = f"{SAVE_DIR}/intrusion_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
                cv2.imwrite(filename, frame)
                print(f"Saved: {filename}")
                last_alert_time = time.time()

            h, w = frame.shape[:2]
            display_frame = cv2.resize(frame, (DISPLAY_WIDTH, int(h * DISPLAY_WIDTH / w)), interpolation=cv2.INTER_AREA)
            cv2.imshow("Intrusion Detection [q=quit]", display_frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

            now = time.time()
            min_interval = 1.0 / MAX_DISPLAY_FPS
            elapsed = now - last_show_time
            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)
            last_show_time = time.time()

    finally:
        capture.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
