import json
import os
import time
from datetime import datetime

import cv2
import numpy as np
from ultralytics import YOLO

RTSP_URL = "rtsp://admin:jay%402024@10.147.31.175:554/Streaming/Channels/101"
ROI_JSON_PATH = "crowd_roi.json"
WINDOW_NAME = "Crowd Violence Detection 10.147.31.175 [q=quit]"
SNAPSHOT_DIR = "crowd_violence_snapshots"
SNAPSHOT_COOLDOWN = 30  # seconds between snapshots
PERSON_THRESHOLD = 5
CONFIDENCE = 0.5
FRAME_SKIP = 4
RECONNECT_DELAY_SEC = 3
DETECT_WIDTH = 640
MAX_DISPLAY_FPS = 12


def load_roi(path: str):
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        points = data.get("roi", [])
        resolution = data.get("resolution", {})
        if len(points) < 3:
            return None, None, None
        return points, int(resolution.get("width", 0)), int(resolution.get("height", 0))
    except Exception:
        return None, None, None


def scale_roi(points, src_w: int, src_h: int, dst_w: int, dst_h: int):
    if not points or src_w <= 0 or src_h <= 0:
        return None
    sx = dst_w / float(src_w)
    sy = dst_h / float(src_h)
    return [[int(x * sx), int(y * sy)] for x, y in points]


def draw_overlay(frame, people_in_roi: int, violent: bool, roi_points):
    h, w = frame.shape[:2]
    if roi_points is not None:
        pts = np.array(roi_points, dtype=np.int32)
        cv2.polylines(frame, [pts], True, (0, 255, 255), 2)
        overlay = frame.copy()
        cv2.fillPoly(overlay, [pts], (0, 255, 255))
        cv2.addWeighted(overlay, 0.12, frame, 0.88, 0, frame)

    if violent:
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 255), -1)
        cv2.addWeighted(overlay, 0.18, frame, 0.82, 0, frame)
        status, color = "VIOLENCE DETECTED", (0, 0, 255)
    else:
        status, color = "NORMAL", (0, 220, 0)

    cv2.rectangle(frame, (0, 0), (w, 70), (0, 0, 0), -1)
    cv2.putText(frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
    cv2.putText(
        frame,
        f"People in ROI: {people_in_roi}  Threshold: {PERSON_THRESHOLD}",
        (10, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        1,
    )
    cv2.putText(
        frame,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        (10, h - 12),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        1,
    )


def main() -> None:
    model = YOLO("yolov8n.pt")
    cv2.setNumThreads(1)
    roi_points_raw, roi_w, roi_h = load_roi(ROI_JSON_PATH)
    if roi_points_raw:
        print(f"Loaded ROI from {ROI_JSON_PATH} with {len(roi_points_raw)} points")
    else:
        print(f"No valid ROI found in {ROI_JSON_PATH}; using full frame")
    print(
        f"CPU mode: detect every {FRAME_SKIP} frames, detect width {DETECT_WIDTH}, "
        f"max display {MAX_DISPLAY_FPS} FPS"
    )

    frame_id = 0
    last_show_time = 0.0
    last_people_in_roi = 0
    last_violent = False
    last_boxes = []
    last_snapshot_time = 0

    while True:
        cap = cv2.VideoCapture(RTSP_URL)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            print(f"Unable to connect, retrying in {RECONNECT_DELAY_SEC}s...")
            cap.release()
            time.sleep(RECONNECT_DELAY_SEC)
            continue

        print("Camera connected. Press q to quit.")
        while True:
            ok, frame = cap.read()
            if not ok:
                print("Frame read failed, reconnecting...")
                break

            frame_id += 1
            h, w = frame.shape[:2]
            display_h = int((DETECT_WIDTH / float(w)) * h)
            frame = cv2.resize(frame, (DETECT_WIDTH, display_h), interpolation=cv2.INTER_AREA)
            h, w = frame.shape[:2]
            roi_points = scale_roi(roi_points_raw, roi_w, roi_h, w, h)
            roi_polygon = np.array(roi_points, dtype=np.int32) if roi_points else None

            if frame_id % FRAME_SKIP == 0:
                results = model(frame, conf=CONFIDENCE, classes=[0], imgsz=640, verbose=False)
                people_in_roi = 0
                new_boxes = []

                for result in results:
                    if result.boxes is None:
                        continue
                    for box in result.boxes:
                        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                        conf = float(box.conf[0])
                        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

                        inside = True
                        if roi_polygon is not None:
                            inside = cv2.pointPolygonTest(roi_polygon, (float(cx), float(cy)), False) >= 0

                        if inside:
                            people_in_roi += 1

                        new_boxes.append((x1, y1, x2, y2, conf, inside))

                last_people_in_roi = people_in_roi
                last_violent = people_in_roi >= PERSON_THRESHOLD
                last_boxes = new_boxes

            for x1, y1, x2, y2, conf, inside in last_boxes:
                color = (0, 255, 0) if inside else (120, 120, 120)
                thickness = 2 if inside else 1
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
                cv2.putText(
                    frame,
                    f"P {conf:.2f}",
                    (x1, max(15, y1 - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    color,
                    1,
                )

            draw_overlay(frame, last_people_in_roi, last_violent, roi_polygon)

            # Save snapshot when crowd threshold is exceeded
            if last_violent and SNAPSHOT_DIR:
                os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                snapshot_path = os.path.join(SNAPSHOT_DIR, f"crowd_{timestamp}.jpg")
                cv2.imwrite(snapshot_path, frame)
                print(f"📸 Crowd snapshot saved: {snapshot_path}")

            cv2.imshow(WINDOW_NAME, frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                cap.release()
                cv2.destroyAllWindows()
                return

            now = time.time()
            min_interval = 1.0 / MAX_DISPLAY_FPS
            elapsed = now - last_show_time
            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)
            last_show_time = time.time()

        cap.release()
        time.sleep(RECONNECT_DELAY_SEC)


if __name__ == "__main__":
    try:
        main()
    finally:
        cv2.destroyAllWindows()
