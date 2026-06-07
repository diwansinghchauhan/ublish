import json

import cv2

RTSP_URL = "rtsp://admin:jay%402024@10.147.31.175:554/Streaming/Channels/101"
OUTPUT_JSON = "crowd_roi.json"
WINDOW_NAME = "Crowd ROI Editor [s=save r=reset q=quit]"
DISPLAY_WIDTH = 1000

points: list[tuple[int, int]] = []
scale = 1.0


def mouse_callback(event, x, y, flags, param):
    del flags, param
    global points

    if event == cv2.EVENT_LBUTTONDOWN:
        points.append((int(x / scale), int(y / scale)))
        print(f"Point added: {points[-1]}")
    elif event == cv2.EVENT_RBUTTONDOWN and points:
        removed = points.pop()
        print(f"Removed point: {removed}")


def main() -> None:
    global scale, points

    cap = cv2.VideoCapture(RTSP_URL)
    if not cap.isOpened():
        print("Unable to connect to RTSP stream")
        return

    ok, frame = cap.read()
    cap.release()
    if not ok:
        print("Failed to read first frame from camera")
        return

    height, width = frame.shape[:2]
    scale = DISPLAY_WIDTH / float(width)
    display_height = int(height * scale)

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_NAME, DISPLAY_WIDTH, display_height)
    cv2.setMouseCallback(WINDOW_NAME, mouse_callback)

    while True:
        canvas = cv2.resize(frame, (DISPLAY_WIDTH, display_height))
        scaled_points = [(int(px * scale), int(py * scale)) for px, py in points]

        for i, point in enumerate(scaled_points):
            cv2.circle(canvas, point, 4, (0, 0, 255), -1)
            if i > 0:
                cv2.line(canvas, scaled_points[i - 1], point, (255, 0, 0), 2)
        if len(scaled_points) > 2:
            cv2.line(canvas, scaled_points[-1], scaled_points[0], (255, 0, 0), 2)

        cv2.putText(
            canvas,
            "Left click add | Right click undo | s save | r reset | q quit",
            (10, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2,
        )
        cv2.imshow(WINDOW_NAME, canvas)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("s"):
            if len(points) < 3:
                print("Need at least 3 points to save ROI")
                continue
            payload = {
                "roi": [[x, y] for x, y in points],
                "resolution": {"width": width, "height": height},
            }
            with open(OUTPUT_JSON, "w", encoding="utf-8") as file:
                json.dump(payload, file, indent=4)
            print(f"ROI saved to {OUTPUT_JSON}")
        elif key == ord("r"):
            points = []
            print("ROI reset")
        elif key == ord("q"):
            break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
