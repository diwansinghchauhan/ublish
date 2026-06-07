import cv2
import time
import os
import subprocess
from ultralytics import YOLO
import threading
from queue import Queue, Empty
import numpy as np
import signal
import sys
from collections import deque
import json

# =========================================
# FFMPEG PATH
# =========================================

FFMPEG_PATH = r"C:\ffmpeg\bin\ffmpeg.exe"

if not os.path.exists(FFMPEG_PATH):
    print(f"⚠️ FFmpeg not found at: {FFMPEG_PATH}")
    exit(1)
else:
    print(f"✅ FFmpeg found at: {FFMPEG_PATH}")

# =========================================
# CONFIG - USE THE WORKING URL
# =========================================

# The URL that works with ffplay
RTSP_URL = "rtsp://admin:abcd%401234@192.168.1.46:554/cam/realmonitor?channel=1&subtype=0"

MODEL_PATH = r"C:\Users\Administrator\Desktop\DETECT\FIRE-SMOKE-192.168.1.46\model\best.pt"

# Detection tuning
CONF_THRESHOLD = 0.7
FIRE_CONF_THRESHOLD = 0.40
SMOKE_CONF_THRESHOLD = 0.60
REQUIRED_CONSECUTIVE_FRAMES = 3
DETECTION_HISTORY_SIZE = 10
ALERT_COOLDOWN = 60
SAVE_DIR = "fire_snapshots"
os.makedirs(SAVE_DIR, exist_ok=True)
DETECT_WIDTH = 640
DETECT_HEIGHT = 360
MIN_DETECTION_AREA = 500
CAPTURE_FPS = 10
TARGET_PROCESS_FPS = 6
NO_FRAME_SLEEP_SEC = 0.02

# =========================================
# SMART DETECTION FILTER
# =========================================

class SmartDetectionFilter:
    def __init__(self, required_consecutive=REQUIRED_CONSECUTIVE_FRAMES):
        self.detection_history = deque(maxlen=DETECTION_HISTORY_SIZE)
        self.required_consecutive = required_consecutive
        self.current_consecutive = 0
        self.last_valid_detection = None
        self.confidence_history = deque(maxlen=5)
        
    def update(self, fire_detected, smoke_detected, boxes_data):
        current_time = time.time()
        frame_detections = {
            'timestamp': current_time,
            'fire': fire_detected,
            'smoke': smoke_detected,
            'boxes': boxes_data
        }
        self.detection_history.append(frame_detections)
        
        if fire_detected or smoke_detected:
            self.current_consecutive += 1
        else:
            self.current_consecutive = 0
            return False, None
        
        if self.current_consecutive < self.required_consecutive:
            return False, None
        
        is_valid, reason = self._analyze_detection(boxes_data)
        
        if is_valid:
            return True, reason
        else:
            print(f"⚠️ Filtered false positive: {reason}")
            return False, reason
    
    def _analyze_detection(self, boxes_data):
        for label, conf, area, (x1, y1, x2, y2) in boxes_data:
            if area < MIN_DETECTION_AREA:
                return False, f"Area too small: {area}"
            
            h, w = 360, 640
            if x1 < 20 or y1 < 20 or x2 > w-20 or y2 > h-20:
                return False, "Detection too close to edge"
            
            width = x2 - x1
            height = y2 - y1
            aspect_ratio = width / height if height > 0 else 0
            
            if label == 'fire':
                if aspect_ratio < 0.3 or aspect_ratio > 3.0:
                    return False, f"Fire wrong aspect ratio: {aspect_ratio:.2f}"
                if conf < FIRE_CONF_THRESHOLD:
                    return False, f"Fire confidence too low: {conf:.2f}"
                    
            elif label == 'smoke':
                if aspect_ratio < 0.2 or aspect_ratio > 4.0:
                    return False, f"Smoke wrong aspect ratio: {aspect_ratio:.2f}"
                if conf < SMOKE_CONF_THRESHOLD:
                    return False, f"Smoke confidence too low: {conf:.2f}"
        
        return True, "Valid detection"
    
    def get_stable_detections(self):
        if len(self.detection_history) < self.required_consecutive:
            return []
        
        detection_counts = {}
        for frame in list(self.detection_history)[-self.required_consecutive:]:
            for box in frame['boxes']:
                label, conf, area, (x1, y1, x2, y2) = box
                grid_x = (x1 + x2) // 100
                grid_y = (y1 + y2) // 100
                key = f"{label}_{grid_x}_{grid_y}"
                
                if key not in detection_counts:
                    detection_counts[key] = {'count': 0, 'box': box}
                detection_counts[key]['count'] += 1
        
        stable_detections = []
        for key, data in detection_counts.items():
            if data['count'] >= self.required_consecutive - 1:
                stable_detections.append(data['box'])
        
        return stable_detections

# =========================================
# FFMPEG CAPTURE - SIMPLIFIED AND WORKING
# =========================================

class FFmpegCapture:
    def __init__(self, rtsp_url, width=DETECT_WIDTH, height=DETECT_HEIGHT):
        self.rtsp_url = rtsp_url
        self.width = width
        self.height = height
        self.frame_size = width * height * 3
        self.frame_queue = Queue(maxsize=2)
        self.running = False
        self.process = None
        self.thread = None
        self.frames_received = 0
        self.last_frame_time = 0
        self.connection_attempts = 0
        
    def _ffmpeg_reader(self):
        """Read frames using FFmpeg"""
        reconnect_delay = 1.0
        
        while self.running:
            try:
                # Simplified FFmpeg command that matches ffplay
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
                
                print(f"🔄 Starting FFmpeg (attempt {self.connection_attempts + 1})...")
                
                # Run FFmpeg and capture both stdout and stderr
                self.process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    bufsize=10**8
                )
                
                # Thread to monitor stderr for errors
                def monitor_stderr():
                    while self.process and self.process.poll() is None:
                        stderr_line = self.process.stderr.readline()
                        if stderr_line:
                            line = stderr_line.decode().strip()
                            # Only show important messages
                            if any(word in line.lower() for word in ['error', 'fail', 'timeout', 'unauthorized', 'invalid']):
                                print(f"⚠️ FFmpeg: {line}")
                
                stderr_thread = threading.Thread(target=monitor_stderr)
                stderr_thread.daemon = True
                stderr_thread.start()
                
                consecutive_empty = 0
                
                while self.running:
                    # Read frame
                    in_bytes = self.process.stdout.read(self.frame_size)
                    
                    if len(in_bytes) == 0:
                        consecutive_empty += 1
                        if consecutive_empty > 30:  # About 3 seconds at 10fps
                            print("⚠️ No data received - connection may be dead")
                            break
                        time.sleep(0.1)
                        continue
                    
                    if len(in_bytes) != self.frame_size:
                        consecutive_empty += 1
                        continue
                    
                    # Successfully got a frame
                    consecutive_empty = 0
                    
                    # Convert to numpy array
                    frame = np.frombuffer(in_bytes, np.uint8).copy()
                    frame = frame.reshape((self.height, self.width, 3))
                    
                    self.frames_received += 1
                    self.last_frame_time = time.time()
                    
                    # First frame received
                    if self.frames_received == 1:
                        print("✅ First frame received!")
                    
                    # Update queue
                    if self.frame_queue.full():
                        try:
                            self.frame_queue.get_nowait()
                        except Empty:
                            pass
                    self.frame_queue.put(frame)
                    
            except Exception as e:
                print(f"❌ FFmpeg error: {e}")
            
            finally:
                if self.process:
                    self.process.terminate()
                    try:
                        self.process.wait(timeout=2)
                    except:
                        self.process.kill()
                    self.process = None
            
            self.connection_attempts += 1
            if self.running:
                print(f"🔄 Reconnecting in {reconnect_delay}s...")
                time.sleep(reconnect_delay)
                reconnect_delay = min(reconnect_delay * 1.5, 5.0)
    
    def start(self):
        """Start capture thread"""
        self.running = True
        self.thread = threading.Thread(target=self._ffmpeg_reader)
        self.thread.daemon = True
        self.thread.start()
        print("🚀 Capture thread started")
        return self
    
    def get_frame(self):
        """Get the latest frame"""
        try:
            return self.frame_queue.get_nowait()
        except Empty:
            return None
    
    def get_stats(self):
        """Get capture statistics"""
        return {
            'frames': self.frames_received,
            'connected': time.time() - self.last_frame_time < 3.0 if self.last_frame_time > 0 else False,
            'attempts': self.connection_attempts,
        }
    
    def stop(self):
        """Stop capture"""
        self.running = False
        if self.process:
            self.process.terminate()
        if self.thread:
            self.thread.join(timeout=3)
        print("🛑 Capture stopped")

# =========================================
# MAIN PROGRAM
# =========================================

def signal_handler(sig, frame):
    print("\n\n🛑 Interrupt received, shutting down...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

print("=" * 60)
print("FIRE/SMOKE DETECTION SYSTEM")
print("=" * 60)

print(f"\n📹 RTSP URL: {RTSP_URL}")

print("\nLoading fire detection model...")
try:
    model = YOLO(MODEL_PATH)
    print("✅ Model loaded successfully")
except Exception as e:
    print(f"❌ Failed to load model: {e}")
    exit(1)

print("\n=== Starting FFmpeg capture ===")
capture = FFmpegCapture(RTSP_URL).start()

# Initialize smart filter
detection_filter = SmartDetectionFilter(required_consecutive=3)

print("\nEstablishing connection...")
time.sleep(2)

frame_count = 0
last_alert_time = 0
last_status_time = time.time()
fps_counter = 0
fps = 0
detection_count = 0
false_positive_count = 0
no_frame_count = 0
last_process_time = 0.0
process_interval = 1.0 / TARGET_PROCESS_FPS if TARGET_PROCESS_FPS > 0 else 0.0

print("\n" + "=" * 60)
print("MAIN LOOP RUNNING - Press 'q' to quit, 's' for stats")
print("=" * 60 + "\n")

while True:
    frame = capture.get_frame()
    
    if frame is None:
        no_frame_count += 1
        if no_frame_count % 50 == 0:
            stats = capture.get_stats()
            print(f"⏳ Waiting for frames... ({no_frame_count}, attempts: {stats['attempts']})")
        time.sleep(NO_FRAME_SLEEP_SEC)
        continue
    
    if no_frame_count > 0:
        print(f"✅ Frame received after {no_frame_count} attempts!")
        no_frame_count = 0
    
    frame_count += 1
    fps_counter += 1

    # Throttle processing to keep CPU usage predictable.
    now = time.time()
    if process_interval > 0 and (now - last_process_time) < process_interval:
        time.sleep(0.001)
        continue
    last_process_time = now
    
    current_time = time.time()
    if current_time - last_status_time >= 5.0:
        fps = fps_counter / 5
        fps_counter = 0
        last_status_time = current_time
        
        stats = capture.get_stats()
        print(f"📊 Frames: {frame_count} | FPS: {fps:.1f} | Detections: {detection_count}")
    
    # Run detection
    try:
        results = model(frame, conf=CONF_THRESHOLD, verbose=False, imgsz=DETECT_WIDTH)
        
        fire_detected = False
        smoke_detected = False
        boxes_data = []
        
        for r in results:
            for box in r.boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                label = model.names[cls]
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                
                area = (x2 - x1) * (y2 - y1)
                boxes_data.append((label.lower(), conf, area, (x1, y1, x2, y2)))
                
                if label.lower() == "fire":
                    color = (0, 0, 255) if conf >= FIRE_CONF_THRESHOLD else (128, 128, 255)
                    fire_detected = True
                elif label.lower() == "smoke":
                    color = (0, 165, 255) if conf >= SMOKE_CONF_THRESHOLD else (128, 128, 128)
                    smoke_detected = True
                else:
                    continue
                
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                conf_text = f"{label.upper()} {conf:.2f}"
                cv2.putText(frame, conf_text, (x1, y1-10), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        should_alert, filter_reason = detection_filter.update(fire_detected, smoke_detected, boxes_data)
        
        if fire_detected or smoke_detected:
            if should_alert:
                detection_count += 1
            else:
                false_positive_count += 1
        
        if should_alert and (current_time - last_alert_time > ALERT_COOLDOWN):
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"{SAVE_DIR}/alert_{timestamp}.jpg"
            cv2.imwrite(filename, frame)
            
            alert_type = "FIRE" if fire_detected else "SMOKE"
            print(f"🚨 {alert_type} ALERT - Saved: {filename}")
            last_alert_time = current_time
        
        # Display
        if fire_detected or smoke_detected:
            text = "FIRE/SMOKE DETECTED"
            color = (0, 0, 255) if fire_detected else (0, 165, 255)
            cv2.putText(frame, text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        cv2.putText(frame, f"Frame: {frame_count}", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        cv2.imshow("Fire/Smoke Detection", frame)
        
    except Exception as e:
        print(f"Detection error: {e}")
    
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('s'):
        stats = capture.get_stats()
        print(f"\n📈 Stats:")
        print(f"   Total frames: {stats['frames']}")
        print(f"   Connection: {'Active' if stats['connected'] else 'Inactive'}")

print("\n=== Cleaning up ===")
capture.stop()
cv2.destroyAllWindows()
print("Program ended")