# camera_distance_system.py

import cv2
import numpy as np
import os
import torch
import pyttsx3
import threading
import time
from deep_sort_realtime.deepsort_tracker import DeepSort
import speech_recognition as sr

# ============================
# 1. Calibration & Utilities
# ============================
def calibrate_camera_from_checkerboard(images_path='checkerboard', board_size=(7, 5), square_size=0.025):
    objp = np.zeros((board_size[0] * board_size[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1, 2)
    objp *= square_size

    objpoints = []
    imgpoints = []
    images = [os.path.join(images_path, f) for f in os.listdir(images_path) if f.endswith(('.jpg', '.png'))]

    for fname in images:
        img = cv2.imread(fname)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        ret, corners = cv2.findChessboardCorners(gray, board_size, None)
        if ret:
            objpoints.append(objp)
            imgpoints.append(corners)

    if len(objpoints) < 5:
        print("⚠️ Not enough valid images for calibration.")
        return None, None

    ret, mtx, dist, _, _ = cv2.calibrateCamera(objpoints, imgpoints, gray.shape[::-1], None, None)
    np.savez('calib_data.npz', mtx=mtx, dist=dist)
    return mtx, dist

if not os.path.exists('calib_data.npz'):
    calibrate_camera_from_checkerboard()
data = np.load('calib_data.npz')
camera_matrix = data['mtx']
dist_coeffs = data['dist']
fx = camera_matrix[0, 0] if camera_matrix is not None else 1100  # fallback

# ============================
# 2. Load Models
# ============================
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

midas = torch.hub.load("intel-isl/MiDaS", "MiDaS_small")
midas_transforms = torch.hub.load("intel-isl/MiDaS", "transforms").small_transform
midas.to(device).eval()

tracker = DeepSort(max_age=5)
yolo = torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True).to(device).eval()
yolo.conf = 0.3; yolo.imgsz = 640

# ============================
# 3. Voice & TTS
# ============================
engine = pyttsx3.init(); engine.setProperty('rate', 150)
def speak_async(text): threading.Thread(target=lambda: engine.say(text) or engine.runAndWait()).start()
rec = sr.Recognizer(); mic = sr.Microphone()

# ============================
# 4. Global Configs
# ============================
REF = {"cup": 80, "knife": 60, "spoon": 60, "person": 250, "bottle": 100, "chair": 180, "car": 300, "dog": 220, "cat": 180}
object_distances = {}; warned = set()

# ============================
# 5. Estimation Logic
# ============================
def estimate_distance_pinhole(obj_width_mm, bbox_px):
    return round((obj_width_mm / 1000 * fx) / bbox_px, 2) if bbox_px else None

# ============================
# 6. Main Loop
# ============================
cap = cv2.VideoCapture(0)
while True:
    ret, frame = cap.read()
    if not ret: break
    h, w, _ = frame.shape

    # MiDaS Depth
    img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    input_tensor = midas_transforms(img_rgb).to(device)
    with torch.no_grad():
        depth = midas(input_tensor)
        depth = torch.nn.functional.interpolate(depth.unsqueeze(1), size=(h, w), mode="bicubic", align_corners=False).squeeze().cpu().numpy()

    # YOLO
    results = yolo(frame)
    object_distances.clear()

    for *xyxy, conf, cls in results.xyxy[0]:
        label = yolo.names[int(cls)]
        x1, y1, x2, y2 = map(int, xyxy)
        if label in REF:
            box_width_px = x2 - x1
            dist = estimate_distance_pinhole(REF[label], box_width_px)
            if not dist: continue

            color = (0, 0, 255) if dist < 1 else (255, 0, 0)
            object_distances[label] = dist
            cv2.putText(frame, f"{label} {dist:.2f}m", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            if label == "person" and label not in warned:
                if dist < 1.0: speak_async("Person is near"); warned.add(label)
                elif dist < 2.0: speak_async("Warning! Person approaching"); warned.add(label)

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

    cv2.imshow("Smart Goggles - Accurate Distance", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()
