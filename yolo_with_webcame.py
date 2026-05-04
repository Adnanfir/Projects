import torch
import cv2
import pyttsx3
import time
import threading

# Initialize Text-to-Speech
engine = pyttsx3.init()
engine.setProperty('rate', 150)

def speak_async(text):
    threading.Thread(target=lambda: engine.say(text) or engine.runAndWait()).start()

# Check for GPU
device = 'cuda' if torch.cuda.is_available() else 'cpu'
print(f"Using device: {device}")

# Load YOLOv5 model on GPU or CPU
model = torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True)
model.to(device)
model.eval()

# Define target objects
TARGET_OBJECTS = {"person", "car", "bus", "bottle", "chair", "cell phone","cup","mug","plate","knife","Hand"}

# Initialize webcam (try external cam first, then fallback)
cap = cv2.VideoCapture(1)
if not cap.isOpened():
    cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1200)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 800)

# Cooldown management for speech
last_spoken_time = 0
cooldown = 2  # seconds between speech outputs

while True:
    ret, frame = cap.read()
    if not ret:
        print("Webcam not detected. Exiting...")
        break

    # Inference
    results = model(frame)

    labels = model.names
    detections = results.xyxy[0]  # [x1, y1, x2, y2, conf, class]

    detected_now = set()

    for *xyxy, conf, cls in detections:
        label = labels[int(cls)]
        if label in TARGET_OBJECTS and conf > 0.4:
            x1, y1, x2, y2 = map(int, xyxy)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"{label} {conf:.2f}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            detected_now.add(label)

    # Announce detected objects
    current_time = time.time()
    if detected_now and current_time - last_spoken_time > cooldown:
        message = " and ".join(detected_now) + "ahead"
        print("Speaking:", message)
        speak_async(message)
        last_spoken_time = current_time

    # Show output frame
    cv2.imshow("Smart Goggles - YOLOv5", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
