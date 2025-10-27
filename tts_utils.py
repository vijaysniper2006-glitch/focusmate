# src/tts_utils.py
import pyttsx3
import threading
import random


class TTS:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.lock = threading.Lock()

    def speak_async(self, text):
        def _speak():
            with self.lock:
                self.engine.say(text)
                self.engine.runAndWait()
        t = threading.Thread(target=_speak, daemon=True)
        t.start()


# Small convenience functions to pick random phrases
def random_nudge():
    phrases = [
        "Hey — eyes on your goal. Stay focused!",
        "Keep your eyes on the book. You got this!",
        "Stay on track, you're doing well."
    ]
    return random.choice(phrases)


def random_praise():
    phrases = [
        "Great focus! Keep it up!",
        "Nice streak! You're doing amazing.",
        "Well done — keep going!"
    ]
    return random.choice(phrases)
