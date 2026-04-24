import cv2
import numpy as np
import time
from collections import deque
from datetime import datetime
from pympler import asizeof
from LocalWebNotifier import LocalWebNotifier
from StatusUpdate import StatusUpdate

# -----------------------
# Configuration
# -----------------------
CAMERA_INDEX = 1          # USB webcam -- Change this for switching between Internal and USB camera
FRAME_INTERVAL = 1.0      # seconds between samples
MINUTES_WINDOW = 5        # consecutive quiet minutes = sleep
MOTION_THRESHOLD = 0.90   # tune this
MAX_FRAME_BUFFER = 5      # how many recent frames to keep for output logging
MAX_EVENT_UPDATES = 1000  # how many raw event updates to keep for output logging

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
prev_small_gray = cv2.resize(prev_gray, (320, 240), interpolation=cv2.INTER_AREA)

quiet_minutes = deque(maxlen=MINUTES_WINDOW)
frame_buffer = deque(maxlen=MAX_FRAME_BUFFER)  # store last MAX_FRAME_BUFFER frames for web display
all_updates = deque(maxlen=MAX_EVENT_UPDATES)  # store last MAX_EVENT_UPDATES status updates for web display
minute_motion = 0
frame_count = 0
minute_start = time.time()

print("Starting sleep detection...\n")

notifier = LocalWebNotifier()
notifier.start()

# -----------------------
# Main loop
# -----------------------
sleep_detected = False
while True:
    time.sleep(FRAME_INTERVAL)

    ret, frame = cap.read()
    if not ret:
        continue

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    small_gray = cv2.resize(gray, (320, 240), interpolation=cv2.INTER_AREA)
    diff = cv2.absdiff(prev_small_gray, small_gray)
    motion = float(np.mean(diff))

    prev_small_gray = small_gray
    minute_motion += motion
    frame_count += 1

    prev_sleep_detected = sleep_detected

    # Check if a minute has passed
    if time.time() - minute_start >= 60:
        avg_motion = minute_motion / max(frame_count, 1)
        timestamp = datetime.now().strftime("%H:%M")

        is_quiet = avg_motion < MOTION_THRESHOLD
        quiet_minutes.append(is_quiet)

        status = "QUIET" if is_quiet else "MOVING"

        print(f"[{timestamp}] avg_motion={avg_motion} → {status}")
        frame_buffer.append((frame, datetime.now()))
    
        sleep_detected = (len(quiet_minutes) == MINUTES_WINDOW and all(quiet_minutes))

        # detect how many consecutive recent minutes in the last window are quiet
        last_consecutive_quiet_minutes = 0
        for quiet in reversed(quiet_minutes):
            if quiet:
                last_consecutive_quiet_minutes += 1
            else:
                break

        if sleep_detected:
            print(f"\n>>> SLEEP DETECTED at ~{timestamp}\n")

        update = StatusUpdate(
            timestamp=datetime.now(),
            avg_motion=avg_motion,
            quiet_minutes=last_consecutive_quiet_minutes,
            sleep_detected=sleep_detected,
            state_changed=(sleep_detected != prev_sleep_detected)
        )

        all_updates.append(update)

        notifier.publish(update, allUpdates=list(all_updates), frames=list(frame_buffer))
        prev_sleep_detected = sleep_detected

        # Reset minute counters
        minute_motion = 0
        frame_count = 0
        minute_start = time.time()

def preprocess_frame(frame):
    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Blur to suppress sensor noise
    gray = cv2.GaussianBlur(gray, (5, 5), 0)

    # Downscale
    small = cv2.resize(gray, (320, 240))

    return small
