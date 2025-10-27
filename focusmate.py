import cv2
import time
import json
import os
from datetime import datetime
from src.session import FocusSession
from src.tts_utils import TTS, random_nudge, random_praise
from src.vision import FaceDetector, is_face_centered_and_large

# ------------------------------
# Load configuration
# ------------------------------
CONFIG_PATH = os.path.join(os.path.dirname(__file__), '..', 'config.json')
with open(CONFIG_PATH, 'r') as f:
    cfg = json.load(f)

BREAK_AFTER_SEC = cfg.get('BREAK_AFTER_SEC', 2400)
BREAK_DURATION_SEC = cfg.get('BREAK_DURATION_SEC', 300)
DISTRACT_SPEAK_AFTER = cfg.get('DISTRACT_SPEAK_AFTER', 10)
PRAISE_AFTER_STREAK = cfg.get('PRAISE_AFTER_STREAK', 1200)
LOG_EVERY_N_SECONDS = cfg.get('LOG_EVERY_N_SECONDS', 1)
FRAME_CENTER_THRESH = cfg.get('FRAME_CENTER_THRESH', 0.2)
MIN_FACE_WIDTH = cfg.get('MIN_FACE_WIDTH', 0.08)
OUTPUT_DIR = cfg.get('OUTPUT_DIR', 'focusmate_outputs')

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------
# Helper function
# ------------------------------
def format_seconds(s):
    s = int(s)
    if s >= 3600:
        return f"{s//3600}h {(s%3600)//60}m {s%60}s"
    if s >= 60:
        return f"{s//60}m {s%60}s"
    return f"{s}s"

# ------------------------------
# Main function
# ------------------------------
def main():
    print("🎯 FocusMate.AI starting... (press 'q' to stop session)")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot open webcam. Exiting.")
        return

    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    face_detector = FaceDetector(min_detection_confidence=0.5)
    tts = TTS()
    session = FocusSession(output_dir=OUTPUT_DIR)
    session.start()

    last_log_time = time.time()
    last_focus_time = time.time()
    last_distract_time = None
    last_break_time = time.time()

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            detections = face_detector.detect(rgb)
            focused = False
            label = "No face detected"

            # ------------------------------
            # Detect face and determine focus
            # ------------------------------
            if detections:
                det = detections[0]
                bbox = det.location_data.relative_bounding_box

                class BBox:
                    def __init__(self, x, y, w, h):
                        self.xmin = x
                        self.ymin = y
                        self.width = w
                        self.height = h

                box = BBox(bbox.xmin, bbox.ymin, bbox.width, bbox.height)
                centered = is_face_centered_and_large(box, frame_w, frame_h, FRAME_CENTER_THRESH, MIN_FACE_WIDTH)

                if centered and not session.in_break:
                    focused = True
                    label = "Focused"
                    session.focused_frames += 1
                    last_focus_time = time.time()

                    # Praise after long streak
                    if session.focused_time() % PRAISE_AFTER_STREAK < 2:
                        tts.speak(random_praise())

                else:
                    label = "Distracted"
                    session.distracted_frames += 1

            else:
                label = "No face detected"
                session.distracted_frames += 1

            # ------------------------------
            # Handle distraction feedback
            # ------------------------------
            if label != "Focused":
                if not last_distract_time:
                    last_distract_time = time.time()
                elif time.time() - last_distract_time > DISTRACT_SPEAK_AFTER and not session.in_break:
                    tts.speak(random_nudge())
                    last_distract_time = time.time()
            else:
                last_distract_time = None

            # ------------------------------
            # Handle break recommendation
            # ------------------------------
            elapsed_focus = session.focused_time()
            if elapsed_focus > BREAK_AFTER_SEC and not session.in_break:
                tts.speak("You've been focused for a long time. Take a short break!")
                session.start_break()
                last_break_time = time.time()

            if session.in_break and (time.time() - last_break_time > BREAK_DURATION_SEC):
                session.end_break()
                tts.speak("Break over. Let's get back to work!")

            # ------------------------------
            # Log progress periodically
            # ------------------------------
            if time.time() - last_log_time > LOG_EVERY_N_SECONDS:
                session.log_frame(focused)
                last_log_time = time.time()

            # ------------------------------
            # Display overlay
            # ------------------------------
            status_color = (0, 255, 0) if label == "Focused" else (0, 0, 255)
            cv2.putText(frame, f"Status: {label}", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
            cv2.putText(frame, f"Focused: {format_seconds(session.focused_time())}", (30, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            cv2.putText(frame, f"Distracted: {format_seconds(session.distracted_time())}", (30, 140),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

            if session.in_break:
                cv2.putText(frame, "On Break...", (200, 200),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3)

            cv2.imshow("FocusMate.AI - Press 'q' to quit", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("🛑 Interrupted by user.")

    finally:
        session.stop()
        cap.release()
        cv2.destroyAllWindows()
        print("✅ FocusMate session ended.")
        session.save_report()

# ------------------------------
# Entry point
# ------------------------------
if __name__ == "__main__":
    main()
