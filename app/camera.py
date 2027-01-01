"""Webcam + MediaPipe face landmarks in a background thread. Nothing is saved or uploaded."""
import hashlib
import sys
import threading
import time
import urllib.request
from pathlib import Path

from gaze import features

MODEL = Path(__file__).with_name("face_landmarker.task")
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task")
MODEL_SHA256 = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"


def load_model():
    """Model bytes; downloaded once if the file is missing."""
    if MODEL.exists():
        return MODEL.read_bytes()
    with urllib.request.urlopen(MODEL_URL, timeout=30) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != MODEL_SHA256:
        raise OSError("the downloaded model is damaged")
    MODEL.write_bytes(data)
    return data


class Camera:
    def __init__(self, index=0, preview_width=168):
        self.index, self.preview_width = index, preview_width
        self.state = "off"  # off, starting, ready, lost, error
        self.error = ""
        self.result = (0, None, None)  # frame number, Features or None, preview (RGB array)
        self._stop = threading.Event()
        self._thread = None

    @property
    def latest(self):
        return self.result[1]

    def start(self):
        self.state, self.error = "starting", ""
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def close(self):
        self._stop.set()
        if self._thread:
            self._thread.join(3)

    def _fail(self, text):
        self.error, self.state = text, "error"

    def _open(self, cv2):
        backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if sys.platform == "win32" else [cv2.CAP_ANY]
        for backend in backends:
            cap = cv2.VideoCapture(self.index, backend)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            if cap.isOpened() and cap.read()[0]:
                return cap
            cap.release()
        return None

    def _run(self):
        try:
            # Imported here because loading takes seconds and would freeze the window
            import cv2
            import mediapipe as mp
            from mediapipe.tasks.python import BaseOptions, vision
            landmarker = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_buffer=load_model()),
                running_mode=vision.RunningMode.VIDEO, num_faces=1))
        except Exception as e:
            print("Face tracking error:", repr(e), file=sys.stderr)
            return self._fail("Face tracking did not load. Check your internet connection and try again.")
        cap = None
        try:
            cap = self._open(cv2)
            if cap is None:
                return self._fail("No camera image. Connect a camera, close other programs using it, "
                                  "and allow camera access in Windows settings.")
            number, t0 = 0, time.perf_counter()
            while not self._stop.is_set():
                # Every second frame is enough (about 15 per second) and saves CPU
                ok, frame = cap.read() if cap is not None and cap.grab() else (False, None)
                if not ok:
                    self.state = "lost"
                    self.result = (number, None, self.result[2])
                    if cap is not None:
                        cap.release()
                    self._stop.wait(2)
                    cap = None if self._stop.is_set() else self._open(cv2)
                    continue
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w = rgb.shape[:2]
                faces = landmarker.detect_for_video(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                    int((time.perf_counter() - t0) * 1000)).face_landmarks
                f = features(faces[0], w, h) if faces and len(faces[0]) >= 478 else None
                small = cv2.resize(rgb, (self.preview_width, self.preview_width * h // w),
                                   interpolation=cv2.INTER_AREA)
                number += 1
                self.result = (number, f, small[:, ::-1].copy())
                self.state = "ready"
        except Exception as e:
            print("Camera error:", repr(e), file=sys.stderr)
            self._fail("The camera stopped working. Try again.")
        finally:
            if cap is not None:
                cap.release()
            landmarker.close()
