import cv2
import numpy as np
import time
from collections import deque
from datetime import datetime

# -----------------------
# Configuration
# -----------------------
CAMERA_INDEX = 0          # USB webcam
FRAME_INTERVAL = 1.0      # seconds between samples
MINUTES_WINDOW = 5        # consecutive quiet minutes = sleep
MOTION_THRESHOLD = 0.90   # tune this

# -----------------------
# Setup
# -----------------------
print("Initializing OpenCV video capture..")
cap = cv2.VideoCapture(CAMERA_INDEX)

print("Warming up camera..")
time.sleep(2)  # camera warmup

print("Capturing image..")
ret, prev = cap.read()

print("Converting to grayscale..")
prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)

quiet_minutes = deque(maxlen=MINUTES_WINDOW)
minute_motion = 0
frame_count = 0
minute_start = time.time()

print("Starting sleep detection...\n")

# -----------------------
# Main loop
# -----------------------
while True:
    time.sleep(FRAME_INTERVAL)

    ret, frame = cap.read()
    if not ret:
        continue

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    diff = cv2.absdiff(prev_gray, gray)
    motion = np.mean(diff)

    prev_gray = gray
    minute_motion += motion
    frame_count += 1

    # Check if a minute has passed
    if time.time() - minute_start >= 60:
        avg_motion = minute_motion / max(frame_count, 1)
        timestamp = datetime.now().strftime("%H:%M")

        is_quiet = avg_motion < MOTION_THRESHOLD
        quiet_minutes.append(is_quiet)

        status = "QUIET" if is_quiet else "MOVING"

        print(f"[{timestamp}] avg_motion={avg_motion} → {status}")

        if len(quiet_minutes) == MINUTES_WINDOW and all(quiet_minutes):
            print(f"\n>>> SLEEP DETECTED at ~{timestamp}\n")

        # Reset minute counters
        minute_motion = 0
        frame_count = 0
        minute_start = time.time()
