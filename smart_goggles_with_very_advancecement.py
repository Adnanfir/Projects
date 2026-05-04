# smart_goggles_yolov8.py
import time
import threading
import cv2
import pyttsx3
import speech_recognition as sr
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort

# -------------------------
# Text-to-Speech (non-block)
# -------------------------
engine = pyttsx3.init()
engine.setProperty("rate", 150)
def speak_async(text):
    threading.Thread(target=lambda: engine.say(text) or engine.runAndWait(), daemon=True).start()

# -------------------------
# Voice recognition setup
# -------------------------
rec = sr.Recognizer()
mic = sr.Microphone()
is_listening = False
is_scanning = False
current_mode = "Unknown"

# -------------------------
# Load YOLOv8
# -------------------------
device = 0  # 0 -> first CUDA device if available, or CPU fallback handled by ultralytics
print("Loading YOLOv8 (this may take a moment)...")
model = YOLO("yolov8s.pt")   # will download weights automatically if not present
# You can tweak model.predict parameters later (imgsz, conf, etc.)

# -------------------------
# Tracker
# -------------------------
tracker = DeepSort(max_age=5)

# -------------------------
# Environment modes (expanded)
# -------------------------
ENV_MODES = {
    "Kitchen": {"triggers": {"cup", "knife", "spoon", "bottle", "fork", "plate", "bowl", "pan",
                             "pot", "oven", "microwave", "stove", "sink", "food", "refrigerator",
                             "toaster", "kettle"}},
    "Bedroom": {"triggers": {"bed", "sofa", "lamp", "pillow", "blanket", "wardrobe",
                             "dresser", "mirror", "chair", "table", "nightstand"}},
    "Road": {"triggers": {"car", "bus", "motorcycle", "truck", "bicycle", "traffic light",
                          "stop sign", "person", "fire hydrant", "street sign"}},
    "Garden": {"triggers": {"tree", "plant", "flower", "bench", "grass", "bush", "fountain",
                            "bird", "dog", "cat"}},
    "Bathroom": {"triggers": {"toilet", "sink", "bathtub", "shower", "towel", "soap",
                              "toothbrush", "washbasin"}},
    "Common room": {"triggers": set()}
}

object_labels = set()

# -------------------------
# Voice thread
# -------------------------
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
                    if "is it human or animal" in cmd:
                        speak_type()
                    elif "surroundings" in cmd:
                        is_scanning = True
                        threading.Thread(target=scan_environment, daemon=True).start()
                    elif "what do you see" in cmd:
                        speak_async(", ".join(sorted(object_labels)) or "Nothing")
                    elif "how many objects" in cmd:
                        speak_async(f"I see {len(object_labels)} objects")
                    elif "what is the current mode" in cmd:
                        speak_async(f"Current mode is {current_mode}")
                    is_listening = False
            except sr.WaitTimeoutError:
                continue
            except Exception as e:
                # keep listening even if recognition failed
                print("Voice error:", e)
                continue

threading.Thread(target=voice_thread, daemon=True).start()

# -------------------------
# Helper voice functions
# -------------------------
def speak_type():
    types = {'person': 'human', 'cat': 'animal', 'dog': 'animal'}
    for l in object_labels:
        if l in types:
            speak_async(f"It is a {types[l]}")
            return
    speak_async("Nothing detected")

def scan_environment():
    global is_scanning, current_mode
    start = time.time()
    scanned = set()
    speak_async("Scanning surroundings")
    while time.time() - start < 5:
        time.sleep(0.5)
        scanned.update(object_labels)
    for mode, config in ENV_MODES.items():
        if config["triggers"] and config["triggers"].intersection(scanned):
            current_mode = mode
            speak_async(f"You are in the {mode}")
            is_scanning = False
            return
    current_mode = "Common room"
    speak_async("You are in a common room")
    is_scanning = False

# -------------------------
# Initial mode assignment (startup scan)
# -------------------------
def assign_initial_mode(cap, scan_seconds=5):
    global current_mode
    speak_async("Determining mode, please wait")
    start = time.time()
    detected_objects = set()
    while time.time() - start < scan_seconds:
        ret, frame = cap.read()
        if not ret:
            break
        # YOLOv8 inference (fast single-frame call)
        results = model(frame, imgsz=640, conf=0.2)  # returns a Results object (list-like)
        # results may contain multiple result entries; take the first (frame) result
        res = results[0]
        # boxes: res.boxes, classes: res.boxes.cls, xyxy: res.boxes.xyxy
        if hasattr(res, "boxes"):
            for box in res.boxes:
                cls = int(box.cls.cpu().numpy()) if hasattr(box, "cls") else int(box[5])
                label = model.names.get(cls, str(cls)).lower()
                detected_objects.add(label)
    # decide mode
    for mode, config in ENV_MODES.items():
        if config["triggers"] and config["triggers"].intersection(detected_objects):
            current_mode = mode
            speak_async(f"Mode set to {mode}")
            return
    current_mode = "Common room"
    speak_async("Mode set to common room")


# -------------------------
# Utility: draw status box top-right
# -------------------------
def draw_status_box(frame, status_text, bgcolor=(0, 120, 200), text_color=(255,255,255)):
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.6
    thickness = 2
    (tw, th), _ = cv2.getTextSize(status_text, font, font_scale, thickness)
    pad = 8
    x2 = frame.shape[1] - 10
    x1 = x2 - tw - pad*2
    y1 = 10
    y2 = y1 + th + pad*2
    # background rectangle
    cv2.rectangle(frame, (x1, y1), (x2, y2), bgcolor, -1)
    # text
    cv2.putText(frame, status_text, (x1 + pad, y1 + th + (pad//2) - 2),
                font, font_scale, text_color, thickness, cv2.LINE_AA)

# -------------------------
# Main loop
# -------------------------
def main():
    global object_labels
    cap = cv2.VideoCapture(0)
    time.sleep(0.5)
    assign_initial_mode(cap, scan_seconds=5)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # YOLOv8 inference (single-frame)
        results = model(frame, imgsz=640, conf=0.2)  # returns a Results object
        res = results[0]

        detections_for_tracker = []
        object_labels.clear()

        if hasattr(res, "boxes"):
            for box in res.boxes:
                xyxy = box.xyxy.cpu().numpy().astype(int)[0]  # [x1,y1,x2,y2]
                conf = float(box.conf.cpu().numpy()) if hasattr(box, "conf") else float(box[4])
                cls = int(box.cls.cpu().numpy()) if hasattr(box, "cls") else int(box[5])
                label = model.names.get(cls, str(cls))
                object_labels.add(label.lower())
                x1, y1, x2, y2 = xyxy
                detections_for_tracker.append(([x1, y1, x2 - x1, y2 - y1], conf, label))

        # Update tracker
        tracks = tracker.update_tracks(detections_for_tracker, frame=frame)

        # Draw tracked boxes
        for track in tracks:
            if not track.is_confirmed():
                continue
            label = track.get_det_class()
            x1, y1, x2, y2 = map(int, track.to_ltrb())
            tid = track.track_id
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)
            cv2.putText(frame, f"{label} ID:{tid}", (x1, y1 - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

        # Draw current mode in top-right
        draw_status_box(frame, f"Mode: {current_mode}")

        # Show frame
        cv2.imshow("Smart Goggles (YOLOv8)", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
