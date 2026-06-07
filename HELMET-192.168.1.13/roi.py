import cv2
import json

RTSP_URL = "rtsp://admin:admin@192.168.1.13:554/Streaming/Channels/101"
OUTPUT_JSON = "roi.json"

points = []
scale = 1.0  # global scale

# ==========================
# Mouse Callback Function
# ==========================
def mouse_callback(event, x, y, flags, param):
    global points, scale

    if event == cv2.EVENT_LBUTTONDOWN:
        # Convert from resized → original coordinates
        orig_x = int(x / scale)
        orig_y = int(y / scale)
        points.append((orig_x, orig_y))
        print(f"Point added: {(orig_x, orig_y)}")

    elif event == cv2.EVENT_RBUTTONDOWN:
        if len(points) > 0:
            removed = points.pop()
            print(f"Removed point: {removed}")


# ==========================
# Connect to RTSP
# ==========================
cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("❌ Unable to connect to RTSP stream")
    exit()

# Read first frame
ret, frame = cap.read()

if not ret:
    print("❌ Failed to grab frame")
    exit()

# Get resolution
height, width = frame.shape[:2]
print(f"✅ Stream Resolution: {width} x {height}")

clone = frame.copy()

# ==========================
# DISPLAY CONFIG (ADAPTIVE SIZE)
# ==========================
MAX_WIDTH = 800  # max window width (change if needed)

h, w = clone.shape[:2]

if w > MAX_WIDTH:
    scale = MAX_WIDTH / w
else:
    scale = 1.0

display_width = int(w * scale)
display_height = int(h * scale)

# Window setup
cv2.namedWindow("Draw ROI", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Draw ROI", display_width, display_height)
cv2.setMouseCallback("Draw ROI", mouse_callback)

# ==========================
# Drawing Loop
# ==========================
while True:
    display = clone.copy()

    # Resize frame for display
    display_resized = cv2.resize(display, (display_width, display_height))

    # Scale points for display
    scaled_points = []
    for point in points:
        scaled_x = int(point[0] * scale)
        scaled_y = int(point[1] * scale)
        scaled_points.append((scaled_x, scaled_y))

    # Draw points
    for i, point in enumerate(scaled_points):
        cv2.circle(display_resized, point, 5, (0, 0, 255), -1)

        if i > 0:
            cv2.line(display_resized, scaled_points[i - 1], point, (255, 0, 0), 2)

    # Close polygon
    if len(scaled_points) > 2:
        cv2.line(display_resized, scaled_points[-1], scaled_points[0], (255, 0, 0), 2)

    # Instructions
    cv2.putText(display_resized,
                "Left Click: Add | Right Click: Undo | S: Save | R: Reset | Q: Quit",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2)

    cv2.imshow("Draw ROI", display_resized)

    key = cv2.waitKey(1) & 0xFF

    # Save ROI
    if key == ord('s'):
        if len(points) < 3:
            print("⚠️ Need at least 3 points to save ROI")
            continue

        roi_data = {
            "roi": points,
            "resolution": {
                "width": width,
                "height": height
            }
        }

        with open(OUTPUT_JSON, "w") as f:
            json.dump(roi_data, f, indent=4)

        print(f"✅ ROI saved to {OUTPUT_JSON}")

    # Reset
    elif key == ord('r'):
        points = []
        print("🔄 ROI reset")

    # Quit
    elif key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()