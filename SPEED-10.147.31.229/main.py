from collections import defaultdict, deque
import csv
import time
import threading
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

import supervision as sv

SOURCE = np.array([
    [724, 369],   # Top-Left
    [996, 344],   # Top-Right
    [1642, 709],  # Bottom-Right
    [1043, 944]   # Bottom-Left
])
SOURCE_REFERENCE_RESOLUTION = (1920, 1080)

TARGET_WIDTH = 4
TARGET_HEIGHT = 13

TARGET = np.array(
    [
        [0, 0],
        [TARGET_WIDTH - 1, 0],
        [TARGET_WIDTH - 1, TARGET_HEIGHT - 1],
        [0, TARGET_HEIGHT - 1],
    ]
)

CLASS_ID_TO_NAME = {
    0: "Two Wheeler",
    1: "Three Wheeler",
    2: "Four Wheeler",
    3: "Heavy Vehicle",
    4: "Bus",
}

SNAPSHOT_DIR = Path("speed_snapshots")
LOG_DIR = Path("speed_logs")
SNAPSHOT_SPEED_THRESHOLD_KMH = 30.0


class ViewTransformer:
    def __init__(self, source: np.ndarray, target: np.ndarray) -> None:
        source = source.astype(np.float32)
        target = target.astype(np.float32)
        self.m = cv2.getPerspectiveTransform(source, target)

    def transform_points(self, points: np.ndarray) -> np.ndarray:
        if points.size == 0:
            return points
        reshaped_points = points.reshape(-1, 1, 2).astype(np.float32)
        transformed_points = cv2.perspectiveTransform(reshaped_points, self.m)
        return transformed_points.reshape(-1, 2)


class ThreadedVideoStream:
    def __init__(self, source: str) -> None:
        self.source = source
        self.capture = cv2.VideoCapture(source)
        if not self.capture.isOpened():
            raise RuntimeError(f"Could not open stream: {source}")
        self.lock = threading.Lock()
        self.latest_frame: np.ndarray | None = None
        self.running = False
        self.thread: threading.Thread | None = None

    def start(self) -> "ThreadedVideoStream":
        self.running = True
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()
        return self

    def _update(self) -> None:
        while self.running:
            success, frame = self.capture.read()
            if not success:
                time.sleep(0.01)
                continue
            with self.lock:
                self.latest_frame = frame

    def read(self) -> np.ndarray | None:
        with self.lock:
            if self.latest_frame is None:
                return None
            return self.latest_frame.copy()

    def get(self, prop: int) -> float:
        return self.capture.get(prop)

    def stop(self) -> None:
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        self.capture.release()


def scale_polygon_to_video_resolution(
    polygon: np.ndarray,
    source_resolution_wh: tuple[int, int],
    target_resolution_wh: tuple[int, int],
) -> np.ndarray:
    source_w, source_h = source_resolution_wh
    target_w, target_h = target_resolution_wh
    scale_x = target_w / source_w
    scale_y = target_h / source_h
    scaled_polygon = polygon.astype(np.float32).copy()
    scaled_polygon[:, 0] *= scale_x
    scaled_polygon[:, 1] *= scale_y
    return scaled_polygon


def save_vehicle_snapshot(
    snapshot_dir: Path,
    tracker_id: int,
    class_name: str,
    speed_kmh: float,
    frame: np.ndarray,
    xyxy: np.ndarray,
) -> Path | None:
    x1, y1, x2, y2 = xyxy.astype(int)
    frame_h, frame_w = frame.shape[:2]
    x1 = max(0, min(x1, frame_w - 1))
    y1 = max(0, min(y1, frame_h - 1))
    x2 = max(0, min(x2, frame_w - 1))
    y2 = max(0, min(y2, frame_h - 1))
    if x2 <= x1 or y2 <= y1:
        return None
    snapshot_frame = frame.copy()
    label = f"{class_name} #{tracker_id} TOP: {int(speed_kmh)} km/h"
    cv2.rectangle(snapshot_frame, (x1, y1), (x2, y2), (0, 255, 255), 2)
    text_y = y1 - 10 if y1 - 10 > 20 else y1 + 24
    cv2.putText(
        snapshot_frame, label, (x1, text_y),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA,
    )
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    safe_class_name = class_name.lower().replace(" ", "_")
    file_path = snapshot_dir / (
        f"{timestamp}_id{tracker_id}_{safe_class_name}_TOP{int(speed_kmh)}kmh.jpg"
    )
    if cv2.imwrite(str(file_path), snapshot_frame):
        return file_path
    return None


def get_csv_writer(log_dir: Path) -> tuple:
    log_dir.mkdir(parents=True, exist_ok=True)
    date_str = time.strftime("%Y%m%d")
    csv_path = log_dir / f"speed_log_{date_str}.csv"
    file_exists = csv_path.exists()
    f = open(csv_path, "a", newline="")
    writer = csv.writer(f)
    if not file_exists:
        writer.writerow([
            "timestamp", "tracker_id", "vehicle_type",
            "top_speed_kmh", "avg_confidence", "snapshot_saved"
        ])
        f.flush()
    return f, writer, csv_path


def main(
    source_video_path: str = "rtsp://admin:admin@192.168.1.2:554/h264/ch1/main/av_stream",
    confidence_threshold: float = 0.5,
    iou_threshold: float = 0.7,
    output_scale: float = 0.5,
):
    """
    Vehicle Speed Estimation — records TOP speed per vehicle in ROI.

    Args:
        source_video_path: RTSP stream or video file path
        confidence_threshold: Confidence threshold for YOLO
        iou_threshold: IOU threshold for NMS
        output_scale: Scale factor for display window
    """
    if output_scale <= 0:
        raise ValueError("output_scale must be > 0")

    stream = ThreadedVideoStream(source_video_path).start()

    stream_width = int(stream.get(cv2.CAP_PROP_FRAME_WIDTH))
    stream_height = int(stream.get(cv2.CAP_PROP_FRAME_HEIGHT))
    stream_fps = int(round(stream.get(cv2.CAP_PROP_FPS)))
    if stream_width <= 0 or stream_height <= 0:
        stream.stop()
        raise ValueError("Could not read stream resolution from RTSP source")
    if stream_fps <= 0:
        stream_fps = 25

    video_info = sv.VideoInfo(
        width=stream_width,
        height=stream_height,
        fps=stream_fps,
        total_frames=None,
    )

    output_resolution_wh = (
        max(2, int(round(video_info.width * output_scale))),
        max(2, int(round(video_info.height * output_scale))),
    )

    model = YOLO("best.pt")
    model.overrides["verbose"] = False
    model_class_ids = sorted(model.names.keys())

    byte_track = sv.ByteTrack(
        frame_rate=video_info.fps, track_activation_threshold=confidence_threshold
    )

    thickness = sv.calculate_optimal_line_thickness(resolution_wh=video_info.resolution_wh)
    text_scale = sv.calculate_optimal_text_scale(resolution_wh=video_info.resolution_wh)
    box_annotator = sv.BoxAnnotator(thickness=thickness)
    label_annotator = sv.LabelAnnotator(
        text_scale=text_scale,
        text_thickness=thickness,
        text_position=sv.Position.BOTTOM_CENTER,
    )
    trace_annotator = sv.TraceAnnotator(
        thickness=thickness,
        trace_length=video_info.fps * 2,
        position=sv.Position.BOTTOM_CENTER,
    )

    scaled_source = scale_polygon_to_video_resolution(
        polygon=SOURCE,
        source_resolution_wh=SOURCE_REFERENCE_RESOLUTION,
        target_resolution_wh=video_info.resolution_wh,
    )
    roi_polygon = scaled_source.astype(np.int32).reshape((-1, 1, 2))
    polygon_zone = sv.PolygonZone(polygon=scaled_source)
    view_transformer = ViewTransformer(source=scaled_source, target=TARGET)

    coordinates = defaultdict(lambda: deque(maxlen=video_info.fps))
    speed_window = defaultdict(lambda: deque(maxlen=7))
    confidence_history = defaultdict(list)
    tracked_in_roi: set[int] = set()
    missing_frames = defaultdict(int)
    finalized_ids: set[int] = set()

    # KEY: stores the single best (top speed) frame data per tracker_id
    # Format: { tracker_id: (top_speed, frame, xyxy, class_name) }
    top_speed_record: dict[int, tuple[float, np.ndarray, np.ndarray, str]] = {}

    exit_confirmation_frames = max(3, int(video_info.fps * 0.4))
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)

    csv_file, csv_writer, csv_path = get_csv_writer(LOG_DIR)
    print(f"📝 Logging all vehicles to: {csv_path}")

    last_terminal_log_time: dict[int, float] = {}
    terminal_log_interval_s = 1.0
    processing_fps = 0.0
    previous_timestamp = time.perf_counter()

    try:
        while True:
            frame = stream.read()
            if frame is None:
                time.sleep(0.005)
                continue

            result = model(
                frame,
                conf=confidence_threshold,
                iou=iou_threshold,
                classes=model_class_ids,
                verbose=False,
            )[0]
            detections = sv.Detections.from_ultralytics(result)
            if detections.class_id is not None:
                detections = detections[np.isin(detections.class_id, model_class_ids)]
            detections = detections[polygon_zone.trigger(detections)]
            detections = byte_track.update_with_detections(detections=detections)

            points = detections.get_anchors_coordinates(anchor=sv.Position.BOTTOM_CENTER)
            points = view_transformer.transform_points(points=points).astype(int)

            if detections.tracker_id is not None:
                current_time = time.perf_counter()
                for tracker_id, [_, y] in zip(detections.tracker_id, points):
                    coordinates[int(tracker_id)].append((y, current_time))

            current_ids: set[int] = set()
            labels = []

            for i, tracker_id in enumerate(detections.tracker_id):
                tracker_id = int(tracker_id)
                current_ids.add(tracker_id)

                class_name = "Vehicle"
                if detections.class_id is not None:
                    class_name = CLASS_ID_TO_NAME.get(int(detections.class_id[i]), class_name)
                confidence = (
                    float(detections.confidence[i])
                    if detections.confidence is not None else 0.0
                )
                confidence_history[tracker_id].append(confidence)

                if len(coordinates[tracker_id]) < video_info.fps / 2:
                    labels.append(f"{class_name} #{tracker_id} conf:{confidence:.2f}")
                else:
                    coord_latest, time_latest = coordinates[tracker_id][-1]
                    coord_oldest, time_oldest = coordinates[tracker_id][0]
                    distance = abs(coord_latest - coord_oldest)
                    elapsed_time_s = time_latest - time_oldest
                    speed = (distance / elapsed_time_s) * 3.6 if elapsed_time_s > 0 else 0.0
                    speed = speed * 2.0

                    speed_window[tracker_id].append(speed)
                    smoothed_speed = float(np.median(speed_window[tracker_id]))

                    # --- CORE LOGIC: Keep a top-speed record per tracker ---
                    # Initialize once so logging/labels can safely read it even when speed is 0.
                    current_top = top_speed_record.get(tracker_id)
                    if current_top is None or smoothed_speed > current_top[0]:
                        top_speed_record[tracker_id] = (
                            smoothed_speed,
                            frame.copy(),          # frame at peak speed moment
                            detections.xyxy[i].copy(),  # bbox at peak speed moment
                            class_name,
                        )

                    now_s = time.perf_counter()
                    if now_s - last_terminal_log_time.get(tracker_id, 0.0) >= terminal_log_interval_s:
                        print(
                            f"Type: {class_name}, ID: {tracker_id}, "
                            f"Speed: {int(smoothed_speed)} km/h "
                            f"[TOP: {int(top_speed_record[tracker_id][0])} km/h], "
                            f"Conf: {confidence:.2f}"
                        )
                        last_terminal_log_time[tracker_id] = now_s

                    labels.append(
                        f"{class_name} #{tracker_id} {int(smoothed_speed)} km/h "
                        f"[TOP:{int(top_speed_record[tracker_id][0])}]"
                    )

            for tracker_id in current_ids:
                tracked_in_roi.add(tracker_id)
                missing_frames[tracker_id] = 0

            for tracker_id in list(tracked_in_roi):
                if tracker_id in current_ids or tracker_id in finalized_ids:
                    continue

                missing_frames[tracker_id] += 1
                if missing_frames[tracker_id] < exit_confirmation_frames:
                    continue

                # Vehicle has fully exited — use its recorded TOP speed
                record = top_speed_record.get(tracker_id)
                if record:
                    top_speed, peak_frame, peak_xyxy, vehicle_type = record
                    avg_conf = float(np.mean(confidence_history[tracker_id])) if confidence_history[tracker_id] else 0.0
                    snapshot_path = None

                    # Snapshot only if top speed exceeded threshold
                    if peak_frame is not None and top_speed > SNAPSHOT_SPEED_THRESHOLD_KMH:
                        snapshot_path = save_vehicle_snapshot(
                            snapshot_dir=SNAPSHOT_DIR,
                            tracker_id=tracker_id,
                            class_name=vehicle_type,
                            speed_kmh=top_speed,
                            frame=peak_frame,
                            xyxy=peak_xyxy,
                        )

                    # Log ALL vehicles to CSV (top speed only)
                    csv_writer.writerow([
                        time.strftime("%Y-%m-%d %H:%M:%S"),
                        tracker_id,
                        vehicle_type,
                        int(top_speed),
                        round(avg_conf, 2),
                        str(snapshot_path) if snapshot_path else "",
                    ])
                    csv_file.flush()

                    print(
                        f"FINAL -> ID: {tracker_id}, Type: {vehicle_type}, "
                        f"TOP Speed: {int(top_speed)} km/h"
                        + (f", Snapshot: {snapshot_path}" if snapshot_path else "")
                    )

                finalized_ids.add(tracker_id)
                tracked_in_roi.remove(tracker_id)

            annotated_frame = frame.copy()
            annotated_frame = trace_annotator.annotate(scene=annotated_frame, detections=detections)
            annotated_frame = box_annotator.annotate(scene=annotated_frame, detections=detections)
            annotated_frame = label_annotator.annotate(
                scene=annotated_frame, detections=detections, labels=labels
            )
            cv2.polylines(
                annotated_frame, [roi_polygon],
                isClosed=True, color=(0, 255, 255), thickness=thickness,
            )

            rendered_frame = cv2.resize(
                annotated_frame, output_resolution_wh, interpolation=cv2.INTER_AREA,
            )

            current_timestamp = time.perf_counter()
            frame_delta = current_timestamp - previous_timestamp
            if frame_delta > 0:
                instant_fps = 1.0 / frame_delta
                processing_fps = (
                    instant_fps if processing_fps == 0
                    else 0.9 * processing_fps + 0.1 * instant_fps
                )
            previous_timestamp = current_timestamp

            cv2.putText(
                rendered_frame,
                f"Video FPS: {video_info.fps} | Processing FPS: {processing_fps:.1f}",
                (16, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA,
            )

            cv2.imshow("frame", rendered_frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        stream.stop()
        csv_file.close()
        cv2.destroyAllWindows()
        print(f"\n✅ Session ended. Speed log saved to: {csv_path}")


if __name__ == "__main__":
    from jsonargparse import auto_cli, set_parsing_settings
    set_parsing_settings(parse_optionals_as_positionals=True)
    auto_cli(main, as_positional=False)
