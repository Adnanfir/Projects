import cv2
import numpy as np
import pyttsx3
import time

# Text-to-Speech engine
engine = pyttsx3.init()
engine.setProperty('rate', 150)  # Speech rate

# Detect only these important objects
TARGET_OBJECTS = {"person", "car", "bus", "bottle", "chair"}

# MobileNet SSD classes
CLASSES = ["background", "aeroplane", "bicycle", "bird", "boat",
           "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
           "dog", "horse", "motorbike", "person", "pottedplant", "sheep",
           "sofa", "train", "tvmonitor"]

# Load the model
net = cv2.dnn.readNetFromCaffe("MobileNetSSD_deploy.prototxt", "MobileNetSSD_deploy.caffemodel")

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,1024)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT,768)

last_spoken_time = 0
cooldown = 2  # seconds between announcements

while True:
    ret, frame = cap.read()
    if not ret:
        break

    h, w = frame.shape[:2]
    blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)),
                                 0.007843, (300, 300), 127.5)

    net.setInput(blob)
    detections = net.forward()

    detected_now = set()

    for i in range(detections.shape[2]):
        confidence = detections[0, 0, i, 2]
        if confidence > 0.6:
            idx = int(detections[0, 0, i, 1])
            label = CLASSES[idx]

            if label in TARGET_OBJECTS:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                (x1, y1, x2, y2) = box.astype("int")
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"{label}", (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                detected_now.add(label)

    # Speak if something important is newly detected
    current_time = time.time()
    if detected_now and current_time - last_spoken_time > cooldown:
        message = " and ".join(detected_now) + " ahead"
        print(f"Speaking: {message}")
        engine.say(message)
        engine.runAndWait()
        last_spoken_time = current_time

    cv2.imshow("Smart Goggles View", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
import threading

def speak_async(text):
    threading.Thread(target=lambda: engine.say(text) or engine.runAndWait()).start()
speak_async(message)
