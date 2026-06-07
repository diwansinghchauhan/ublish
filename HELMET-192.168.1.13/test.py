import cv2
import time
import json
import numpy as np
from ultralytics import YOLO
from collections import deque
import subprocess
import threading
import queue
import os

# ==============================
# FFMPEG PATH FIX
# ==============================

FFMPEG_PATH = r"C:\ffmpeg\bin\ffmpeg.exe"

if not os.path.exists(FFMPEG_PATH):
    print(f"❌ ERROR: FFmpeg not found at: {FFMPEG_PATH}")
    exit(1)
else:
    print(f"✅ FFmpeg found at: {FFMPEG_PATH}")

ffmpeg_dir = os.path.dirname(FFMPEG_PATH)
os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]

# ==============================
# CONFIG
# ==============================

RTSP_URL = "rtsp://admin:admin@192.168.1.13:554/"
MODEL_PATH = r"C:\Users\Administrator\Desktop\DETECT\HELMET-192.168.1.13\MODEL\best.pt"
ROI_PATH = r"C:\Users\Administrator\Desktop\DETECT\HELMET-192.168.1.13\roi\roi.json"

CONFIDENCE_THRESHOLD = 0.5
DISPLAY_WIDTH = 800
FRAME_SKIP = 2
STABILITY_FRAMES = 5
CAPTURE_FPS = 12
TARGET_PROCESS_FPS = 8
NO_FRAME_SLEEP_SEC = 0.02

# Snapshot settings
SNAPSHOT_DIR = "helmet_snapshots"
SNAPSHOT_COOLDOWN = 30
ALERT_THRESHOLD = 0.5  # When 50%+ of frames show no helmet

# Processing resolution
PROCESS_WIDTH = 640
PROCESS_HEIGHT = 360

# FPS tracking
fps_time = time.time()
fps_counter = 0
current_fps = 0

# ==============================
# LOAD MODEL
# ==============================

print("Loading model...")
model = YOLO(MODEL_PATH)
class_names = model.names
print(f"Model loaded with classes: {list(class_names.values())}")

# ==============================
# LOAD ROI
# ==============================

with open(ROI_PATH, "r") as f:
    roi_data = json.load(f)

roi_original = np.array(roi_data["roi"], dtype=np.float32)
roi_w = roi_data["resolution"]["width"]
roi_h = roi_data["resolution"]["height"]

print("ROI loaded for resolution:", roi_w, "x", roi_h)

# ==============================
# SIMPLIFIED FFMPEG CAPTURE (FIXED)
# ==============================

class SimpleFFmpegCapture:
    def __init__(self, rtsp_url, width=640, height=360):
        self.rtsp_url = rtsp_url
        self.width = width
        self.height = height
        self.frame_size = width * height * 3
        self.process = None
        self.running = False
        self.thread = None
        self.frame_queue = queue.Queue(maxsize=30)
        self.last_frame_time = time.time()
        
    def start(self):
        """Start the FFmpeg process"""
        cmd = [
            FFMPEG_PATH,
            '-rtsp_transport', 'tcp',
            '-i', self.rtsp_url,
            '-vf', f'fps={CAPTURE_FPS},scale={self.width}:{self.height}',
            '-f', 'rawvideo',
            '-pix_fmt', 'bgr24',
            '-an',
            '-vsync', '0',
            '-fflags', 'nobuffer',
            '-flags', 'low_delay',
            '-threads', '1',
            'pipe:1'
        ]
        
        print(f"🔄 Starting FFmpeg...")
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=10**8
            )
            self.running = True
            self.thread = threading.Thread(target=self._reader_thread)
            self.thread.daemon = True
            self.thread.start()
            print("✅ FFmpeg started")
            time.sleep(2)
            return self
        except Exception as e:
            print(f"❌ Failed to start FFmpeg: {e}")
            return None
    
    def _reader_thread(self):
        """Read frames from FFmpeg stdout"""
        while self.running:
            try:
                # Read exactly one frame
                in_bytes = self.process.stdout.read(self.frame_size)
                
                if len(in_bytes) == 0:
                    break
                    
                if len(in_bytes) != self.frame_size:
                    continue
                
                # FIX: Make the array writable with .copy()
                frame = np.frombuffer(in_bytes, np.uint8).copy()
                frame = frame.reshape((self.height, self.width, 3))
                
                self.last_frame_time = time.time()
                
                # Add to queue, drop oldest if full
                if self.frame_queue.full():
                    try:
                        self.frame_queue.get_nowait()
                    except queue.Empty:
                        pass
                self.frame_queue.put(frame)
                
            except Exception as e:
                print(f"⚠️ Reader error: {e}")
                break
        
        print("📹 FFmpeg reader stopped")
    
    def read(self):
        """Get the latest frame"""
        try:
            return self.frame_queue.get_nowait()
        except queue.Empty:
            return None
    
    def stop(self):
        """Stop FFmpeg process"""
        self.running = False
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except:
                self.process.kill()
        if self.thread:
            self.thread.join(timeout=2)

# ==============================
# INITIALIZE
# ==============================

print("=" * 50)
print("SIMPLIFIED FFMPEG CAPTURE")
print("=" * 50)

# Pre-calculate ROI for processing resolution
scale_x = PROCESS_WIDTH / roi_w
scale_y = PROCESS_HEIGHT / roi_h

roi_points_scaled = roi_original.copy()
roi_points_scaled[:, 0] = roi_points_scaled[:, 0] * scale_x
roi_points_scaled[:, 1] = roi_points_scaled[:, 1] * scale_y
roi_points_scaled = roi_points_scaled.astype(np.int32)

print(f"ROI scaled to {PROCESS_WIDTH}x{PROCESS_HEIGHT}")

# Connect to camera
print(f"\nConnecting to camera...")
cap = SimpleFFmpegCapture(RTSP_URL, PROCESS_WIDTH, PROCESS_HEIGHT).start()

if cap is None:
    print("❌ Failed to start capture")
    exit(1)

frame_count = 0
consecutive_failures = 0
helmet_history = deque(maxlen=STABILITY_FRAMES)
last_process_time = 0.0
process_interval = 1.0 / TARGET_PROCESS_FPS if TARGET_PROCESS_FPS > 0 else 0.0
last_snapshot_time = 0

# Warmup
print("\n🔥 Warming up...")
for i in range(10):
    frame = cap.read()
    if frame is not None:
        print(f"  Warmup frame {i+1}: ✓")
    else:
        print(f"  Warmup frame {i+1}: ✗")
    time.sleep(0.2)

print("\n✅ Ready - Starting detection!")
print("=" * 50)

# ==============================
# MAIN LOOP
# ==============================

try:
    while True:
        # Read frame
        frame = cap.read()
        
        if frame is None:
            consecutive_failures += 1
            if consecutive_failures % 10 == 0:
                print(f"⚠️ No frame for {consecutive_failures} attempts")
            
            if consecutive_failures > 50:
                print("🔄 Reconnecting...")
                cap.stop()
                time.sleep(2)
                cap = SimpleFFmpegCapture(RTSP_URL, PROCESS_WIDTH, PROCESS_HEIGHT).start()
                if cap is None:
                    print("❌ Reconnection failed")
                    break
                consecutive_failures = 0
            time.sleep(NO_FRAME_SLEEP_SEC)
            continue
        
        consecutive_failures = 0

        # Throttle processing to control CPU usage
        now = time.time()
        if process_interval > 0 and (now - last_process_time) < process_interval:
            time.sleep(0.001)
            continue
        last_process_time = now

        frame_count += 1
        
        # Update FPS
        if frame_count % FRAME_SKIP == 0:
            fps_counter += 1
            if time.time() - fps_time >= 1.0:
                current_fps = fps_counter
                fps_counter = 0
                fps_time = time.time()
        
        if frame_count % FRAME_SKIP != 0:
            continue
        
        # Draw ROI (frame is now writable thanks to .copy())
        cv2.polylines(frame, [roi_points_scaled], True, (255, 0, 0), 2)
        
        # Run detection
        results = model(frame, verbose=False, imgsz=PROCESS_WIDTH)
        frame_labels = []
        
        for result in results:
            if result.boxes is not None:
                for box in result.boxes:
                    conf = float(box.conf[0])
                    cls = int(box.cls[0])
                    
                    if conf < CONFIDENCE_THRESHOLD:
                        continue
                    
                    label = class_names[cls]
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    
                    # Check ROI
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    inside = cv2.pointPolygonTest(roi_points_scaled, (cx, cy), False)
                    
                    if inside >= 0:
                        frame_labels.append(label)
                        
                        # Draw box
                        color = (0, 0, 255) if label == "No_Safety_Helmet" else (0, 255, 0)
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(
                            frame,
                            f"{label[:3]} {conf:.2f}",
                            (x1, y1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.4,
                            color,
                            1
                        )
        
        # Update history
        helmet_history.append(frame_labels)
        
        # Alert logic
        if len(helmet_history) == STABILITY_FRAMES:
            no_helmet_count = sum(1 for labels in helmet_history 
                                 for label in labels if label == "No_Safety_Helmet")
            total_count = sum(len(labels) for labels in helmet_history)
            
            if total_count > 0 and (no_helmet_count / total_count) > ALERT_THRESHOLD:
                # Alert triggered - save snapshot
                current_time = time.time()
                if (current_time - last_snapshot_time) > SNAPSHOT_COOLDOWN:
                    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    snapshot_path = os.path.join(SNAPSHOT_DIR, f"helmet_{timestamp}.jpg")
                    cv2.imwrite(snapshot_path, frame)
                    print(f"📸 Helmet alert snapshot saved: {snapshot_path}")
                    last_snapshot_time = current_time
                
                cv2.putText(
                    frame,
                    "ALERT!",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 0, 255),
                    2
                )
        
        # Status
        cv2.putText(
            frame,
            f"FPS:{current_fps} Frame:{frame_count}",
            (10, frame.shape[0] - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1
        )
        
        # Display
        cv2.imshow("Helmet Detection [q=quit]", frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("\n🛑 Interrupted by user")

finally:
    cap.stop()
    cv2.destroyAllWindows()
    print("✅ Cleanup complete")