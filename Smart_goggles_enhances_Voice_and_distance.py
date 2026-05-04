import torch, cv2, pyttsx3, time, threading, speech_recognition as sr

# Text-to-Speech
engine = pyttsx3.init()
engine.setProperty('rate', 150)
def speak_async(text):
    threading.Thread(target=lambda: engine.say(text) or engine.runAndWait()).start()

# Voice search state
recognizer = sr.Recognizer()
mic = sr.Microphone()
is_listening = False

# Distance estimation reference sizes (width in pixels at ~1m on your vid feed)
REF_SIZES = {"person":250, "dog":200, "cat":200, "bottle":100, "chair":180, "cup":80}

# Preload model
device = 'cuda' if torch.cuda.is_available() else 'cpu'
print("Device:", device)
model = torch.hub.load('ultralytics/yolov5','yolov5s',pretrained=True).to(device).eval()

# Voice command thread
def listen_thread():
    global is_listening
    with mic as s:
        recognizer.adjust_for_ambient_noise(s, duration=1)
        print("[Voice] Calibrated, ready")
    while True:
        with mic as s:
            try:
                audio = recognizer.listen(s, timeout=5, phrase_time_limit=4)
                cmd = recognizer.recognize_google(audio).lower()
                print("[Heard]:", cmd)
                if "listen to me" in cmd:
                    is_listening = True
                    speak_async("Listening")
                elif is_listening:
                    process_command(cmd)
                    is_listening = False
            except:
                continue

def process_command(cmd):
    if "distance" in cmd:
        say_distance()
    elif "male" in cmd or "female" in cmd:
        say_gender()
    elif "human" in cmd or "animal" in cmd:
        say_type()
    elif "what's ahead" in cmd or "ahead" in cmd:
        announce_ahead()

threading.Thread(target=listen_thread, daemon=True).start()

# Helper pools
detections_global = []  # store last frame detection info
visible_objs = []

def say_distance():
    msgs = []
    for l, w in visible_objs:
        if l in REF_SIZES:
            dist = round(REF_SIZES[l] / w, 2)
            msgs.append(f"{l} ~{dist} meter{'s' if dist>1 else ''}")
    speak_async(", ".join(msgs) if msgs else "No distance info")

def say_gender():
    msg = "Unable to detect gender" 
    for l, w in visible_objs:
        if l == "person":
            # naive: tall(narrow) = male, wider=head/shoulders = female
            aspect = w / REF_SIZES["person"]
            msg = "Male" if aspect < 0.9 else "Female"
            break
    speak_async(msg)

def say_type():
    msg = "No human or animal detected"
    for l, _ in visible_objs:
        if l == "person":
            msg = "It is a human"
            break
        if l in ("dog","cat"):
            msg = "It is an animal"
            break
    speak_async(msg)

def announce_ahead():
    names = [l for l,_ in visible_objs]
    speak_async("Ahead: " + ", ".join(names) if names else "Nothing ahead")

# Main video loop
cap = cv2.VideoCapture(0)
while True:
    ret, frame = cap.read()
    if not ret: break
    res = model(frame)
    dets = res.xyxy[0]
    visible_objs.clear()
    detections_global[:] = dets

    for *xy, conf, cls in dets:
        l = model.names[int(cls)]
        if conf > 0.4 and l in REF_SIZES:
            x1,y1,x2,y2 = map(int,xy)
            w = x2-x1
            visible_objs.append((l,w))
            cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)
            cv2.putText(frame,f"{l}",(x1,y1-10),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)

    cv2.imshow("Smart Goggles", frame)
    if cv2.waitKey(1)&0xFF==ord('q'): break

cap.release()
cv2.destroyAllWindows()
