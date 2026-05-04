import torch
from pathlib import Path
import cv2
import pyttsx3
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent / 'yolov5'))

from yolov5.models.common import DetectMultiBackend
from yolov5.utils.dataloaders import LoadStreams
from yolov5.utils.general import (non_max_suppression, scale_coords)
from yolov5.utils.torch_utils import select_device
import numpy as np
import time

# Text-to-Speech engine
engine = pyttsx3.init()
engine.setProperty('rate', 150)

# Only detect these classes
TARGET_CLASSES = ["person", "car", "bus", "bottle", "chair"]

# Load model
weights = 'yolov5s.pt'  # make sure this file exists
device = select_device('0')  # GPU device 0
model = DetectMultiBackend(weights, device=device)
model.eval()

# Load webcam stream
dataset = LoadStreams(source=0, img_size=640, stride=model.stride, auto=True)

last_spoken_time = 0
cooldown = 2  # seconds

for path, img, im0s, vid_cap, s in dataset:
    img = torch.from_numpy(img).to(device)
    img = img.float() / 255.0
    if img.ndimension() == 3:
        img = img.unsqueeze(0)

    pred = model(img)
    pred = non_max_suppression(pred, 0.5, 0.45, classes=None, agnostic=False)

    detected = set()

    for i, det in enumerate(pred):
        im0 = im0s[i].copy()

        if len(det):
            det[:, :4] = scale_coords(img.shape[2:], det[:, :4], im0.shape).round()

            for *xyxy, conf, cls in reversed(det):
                label = model.names[int(cls)]
                if label in TARGET_CLASSES:
                    detected.add(label)
                    cv2.rectangle(im0, (int(xyxy[0]), int(xyxy[1])),
                                  (int(xyxy[2]), int(xyxy[3])), (0, 255, 0), 2)
                    cv2.putText(im0, label, (int(xyxy[0]), int(xyxy[1]) - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        # Speak detected object(s)
        current_time = time.time()
        if detected and current_time - last_spoken_time > cooldown:
            message = " and ".join(detected) + " ahead"
            print(f"Speaking: {message}")
            engine.say(message)
            engine.runAndWait()
            last_spoken_time = current_time

        cv2.imshow("Smart Goggles View", im0)
        if cv2.waitKey(1) == ord('q'):
            break
