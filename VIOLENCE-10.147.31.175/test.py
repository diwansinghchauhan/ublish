import cv2
import os
import time

from model import Model

RTSP_URL = "rtsp://admin:jay%402024@10.147.31.175:554/Streaming/Channels/101"
WINDOW_NAME = "Violence Detection 10.147.31.175 [q=quit]"
RECONNECT_DELAY_SEC = 3
INFERENCE_EVERY_N_FRAMES = 6
DISPLAY_WIDTH = 960
MODEL_INPUT_SIZE = (320, 180)
MAX_DISPLAY_FPS = 12

SNAPSHOT_DIR = "crowd_snapshots"
SNAPSHOT_COOLDOWN = 30

VIOLENCE_KEYWORDS = ("fight", "violence", "assault", "shoot", "gun", "riot")


def is_violent(label: str) -> bool:
    lower_label = label.lower()
    return any(keyword in lower_label for keyword in VIOLENCE_KEYWORDS)


def draw_overlay(frame, label: str, confidence: float) -> None:
    height, width = frame.shape[:2]
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    violent = is_violent(label)
    if violent:
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (width, height), (0, 0, 255), -1)
        cv2.addWeighted(overlay, 0.2, frame, 0.8, 0, frame)
        status_text = "VIOLENCE DETECTED"
        status_color = (0, 0, 255)
    else:
        status_text = "Normal Activity"
        status_color = (0, 220, 0)

    cv2.putText(frame, status_text, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, status_color, 2)
    cv2.putText(
        frame,
        f"Label: {label}  Confidence: {confidence:.2%}",
        (10, 75),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2,
    )
    cv2.putText(frame, timestamp, (10, height - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)


def run() -> None:
    model = Model()
    print("Starting violence detection camera window...")
    print(
        f"CPU mode: infer every {INFERENCE_EVERY_N_FRAMES} frames, "
        f"model input {MODEL_INPUT_SIZE[0]}x{MODEL_INPUT_SIZE[1]}, max display {MAX_DISPLAY_FPS} FPS"
    )

    frame_id = 0
    last_label = "unknown"
    last_confidence = 0.0
    last_show_time = 0.0
    last_snapshot_time = 0

    while True:
        cap = cv2.VideoCapture(RTSP_URL)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)

        if not cap.isOpened():
            print(f"Unable to open stream, retrying in {RECONNECT_DELAY_SEC}s")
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
            target_h = int((DISPLAY_WIDTH / float(w)) * h)
            frame = cv2.resize(frame, (DISPLAY_WIDTH, target_h), interpolation=cv2.INTER_AREA)

            if frame_id % INFERENCE_EVERY_N_FRAMES == 0:
                model_frame = cv2.resize(frame, MODEL_INPUT_SIZE, interpolation=cv2.INTER_AREA)
                image = cv2.cvtColor(model_frame, cv2.COLOR_BGR2RGB)
                prediction = model.predict(image=image)
                last_label = prediction.get("label", "unknown")
                last_confidence = float(prediction.get("confidence", 0.0))

            draw_overlay(frame, last_label, last_confidence)

            # Save snapshot when violence is detected
            current_time = time.time()
            if is_violent(last_label) and (current_time - last_snapshot_time) > SNAPSHOT_COOLDOWN:
                os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                snapshot_path = os.path.join(SNAPSHOT_DIR, f"violence_{timestamp}.jpg")
                cv2.imwrite(snapshot_path, frame)
                print(f"📸 Violence snapshot saved: {snapshot_path}")
                last_snapshot_time = current_time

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
        run()
    finally:
        cv2.destroyAllWindows()
