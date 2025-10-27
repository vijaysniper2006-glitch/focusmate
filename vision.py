# src/vision.py
import mediapipe as mp
import cv2

mp_face = mp.solutions.face_detection


class FaceDetector:
    def __init__(self, min_detection_confidence=0.5):
        self.detector = mp_face.FaceDetection(
            model_selection=0, min_detection_confidence=min_detection_confidence
        )

    def detect(self, frame_rgb):
        """
        Processes an RGB frame and returns a list of detections
        or None if no faces are detected.
        """
        results = self.detector.process(frame_rgb)
        return results.detections


# Heuristic utility function
def is_face_centered_and_large(
    bbox, frame_w, frame_h, center_thresh=0.20, min_face_w=0.08
):
    """
    Checks if a detected face is approximately centered and large enough.

    bbox: normalized bounding box from mediapipe (values between 0 and 1)
    frame_w, frame_h: width and height of the frame
    center_thresh: allowed horizontal offset from center
    min_face_w: minimum normalized width of the face to consider "large"
    """
    xmin = bbox.xmin
    ymin = bbox.ymin
    width = bbox.width
    height = bbox.height

    center_x = xmin + width / 2.0
    center_y = ymin + height / 2.0

    horiz_offset = abs(center_x - 0.5)
    vert_offset = abs(center_y - 0.5)

    return (horiz_offset <= center_thresh) and (vert_offset <= 0.25) and (width >= min_face_w)
