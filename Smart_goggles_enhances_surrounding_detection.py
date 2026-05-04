import cv2
import torch
import pyttsx3
import time
import threading
import speech_recognition as sr
from ultralytics import YOLO

# Device selection
device = 'cuda' if torch.cuda.is_available() else 'cpu'
print("Model loaded on:", device)

# Text-to-Speech
engine = pyttsx3.init()
engine.setProperty('rate', 150)

def speak_async(text):
    threading.Thread(target=lambda: engine.say(text) or engine.runAndWait()).start()
# Voice Recognition
rec = sr.Recognizer()
mic = sr.Microphone()
is_listening = False
is_scanning = False

# Load YOLOv8 model (nano for fast performance)
model = YOLO('yolov8n.pt').to(device)

# Reference object width (in pixels at ~1 meter distance)
REF = {
    "cup": 80, "knife": 60, "spoon": 60,
    "person": 250, "bottle": 100, "chair": 180
}

# Environment Modes
ENV_MODES = {
    "Kitchen": {"triggers": {"cup", "knife", "spoon", "bottle"}},
    "General room": {"triggers": set()},
    "Bed room": {"triggers": {"bed", "sofa", "cushion", "lamp"}}
}
current_mode = "Default"
last_mode_time = time.time()

# Voice listening thread
def voice_thread():
    global is_listening, is_scanning
    with mic as s:
        rec.adjust_for_ambient_noise(s, duration=1)
    while True:
        with mic as s:
            try:
                audio = rec.listen(s, timeout=5, phrase_time_limit=4)
                cmd = rec.recognize_google(audio).lower()
                print("[heard]:", cmd)
                if "listen to me" in cmd:
                    is_listening = True
                    speak_async("Listening")
                elif is_listening:
                    if "give me distance" in cmd:
                        speak_distances()
                    if "is it human or animal" in cmd:
                        speak_type()
                    if "quick scan" in cmd:
                        is_scanning = True
                        threading.Thread(target=scan_environment, daemon=True).start()
                    is_listening = False
            except:
                pass

threading.Thread(target=voice_thread, daemon=True).start()

# Hold last frame detections
last_objs = []  # list of tuples (label, width_pixels)

def speak_distances():
    msgs = []
    for label, width in last_objs:
        if label in REF and width > 0:
            meters = round((REF[label] / width) * 1.0, 2)
            msgs.append(f"{label} approximately {meters} meters")
    speak_async(", ".join(msgs) if msgs else "No detectable objects for distance.")

def speak_type():
    types = {'person': 'human', 'cat': 'animal', 'dog': 'animal'}
    result = "nothing"
    for label, _ in last_objs:
        if label in types:
            result = types[label]
            break
    speak_async(f"It is a {result}")

def scan_environment():
    global is_scanning
    start = time.time()
    scanned = set()
    speak_async("Scanning environment")
    while time.time() - start < 5:
        time.sleep(0.5)
        for label, _ in last_objs:
            scanned.add(label.lower())

    mode = "General room"
    if ENV_MODES["Kitchen"]["triggers"].intersection(scanned):
        mode = "Kitchen"
    elif ENV_MODES["Bed room"]["triggers"].intersection(scanned):
        mode = "Bed room"

    speak_async(f"You are likely in the {mode}")
    is_scanning = False

# Main camera loop
cap = cv2.VideoCapture(0)
while True:
    ret, frame = cap.read()
    if not ret:
        break

    results = model.predict(frame, verbose=False, device=device)
    boxes = results[0].boxes
    last_objs.clear()
    detected = set()

    for box in boxes:
        cls_id = int(box.cls.item())
        label = model.names[cls_id]
        conf = float(box.conf.item())
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        width = x2 - x1

        if label in REF or label.lower() in ENV_MODES["Kitchen"]["triggers"]:
            last_objs.append((label.lower(), width))
            detected.add(label)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, label, (x1, y1 - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imshow("Smart Goggles - YOLOv8", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
