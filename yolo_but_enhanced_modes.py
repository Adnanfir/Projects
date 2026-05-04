import torch
import cv2
import pyttsx3
import time
import threading
# --- Text-to-Speech Initialization ---
engine = pyttsx3.init()
engine.setProperty('rate', 150)
def speak_async(text):
    threading.Thread(target=lambda: engine.say(text) or engine.runAndWait()).start()
# --- Check for GPU ---
device = 'cuda' if torch.cuda.is_available() else 'cpu'
print(f"Using device: {device}")
# --- Load YOLOv5 Model ---
model = torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True)
model.to(device).eval()
# --- Define All Modes and Target Objects ---
ENVIRONMENT_MODES = {
    "Kitchen": {
        "triggers": {"cup", "knife", "plate", "bottle"},
        "targets": {"cup", "knife", "plate", "bottle", "fork", "spoon", "mug"}
    },
    "Bedroom": {
        "triggers": {"bed", "pillow", "blanket"},
        "targets": {"person", "bed", "pillow", "cell phone"}
    },
    "Living Room": {
        "triggers": {"chair", "sofa", "tv", "remote"},
        "targets": {"chair", "sofa", "tv", "cell phone", "person"}
    },
    "Bathroom": {
        "triggers": {"toilet", "sink", "toothbrush"},
        "targets": {"toilet", "sink", "bottle", "towel"}
    },
    "Stairs": {
        "triggers": {"handrail", "stairs"},
        "targets": {"stairs", "person"}
    },
    "Road": {
        "triggers": {"car", "bus", "motorcycle"},
        "targets": {"car", "bus", "truck", "motorcycle", "person"}
    },
    "Garden": {
        "triggers": {"plant", "tree", "flower"},
        "targets": {"person", "plant", "tree", "dog", "cat"}
    },
    "Default": {
        "triggers": set(),
        "targets": {"person", "car", "chair", "bottle"}
    }
}

# --- Initial State ---
current_mode = "Default"
last_mode_check = 0
mode_check_interval = 8  # seconds
last_mode_switch_time = time.time()
mode_stable_duration = 10  # seconds
last_spoken_time = 0
cooldown = 2

# --- Webcam Initialization ---
cap = cv2.VideoCapture(1)
if not cap.isOpened():
    cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1200)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 800)

while True:
    ret, frame = cap.read()
    if not ret:
        print("Webcam not detected. Exiting...")
        break

    # --- Run YOLO Inference ---
    results = model(frame)
    labels = model.names
    detections = results.xyxy[0]

    detected_now = set()
    for *xyxy, conf, cls in detections:
        label = labels[int(cls)]
        if conf > 0.4:
            detected_now.add(label)

    # --- Detect Current Environment ---
    current_time = time.time()
    if current_time - last_mode_check > mode_check_interval:
        last_mode_check = current_time
        for mode, config in ENVIRONMENT_MODES.items():
            if config["triggers"].issubset(detected_now) and mode != current_mode:
                if current_time - last_mode_switch_time > mode_stable_duration:
                    current_mode = mode
                    speak_async(f"You are now in {mode} mode")
                    print(f"[INFO] Mode changed to: {mode}")
                    last_mode_switch_time = current_time
                break

    # --- Draw Boxes for Target Objects Only ---
    visible_objects = set()
    for *xyxy, conf, cls in detections:
        label = labels[int(cls)]
        if label in ENVIRONMENT_MODES[current_mode]["targets"] and conf > 0.4:
            x1, y1, x2, y2 = map(int, xyxy)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"{label} {conf:.2f}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            visible_objects.add(label)

    # --- Speech Output ---
    if visible_objects and current_time - last_spoken_time > cooldown:
        message = " and ".join(visible_objects) + " ahead"
        speak_async(message)
        last_spoken_time = current_time

    # --- Display Mode and Output Frame ---
    cv2.putText(frame, f"Mode: {current_mode}", (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
    cv2.imshow("Smart Goggles - Environment Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
