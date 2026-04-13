# ascii_camera.py

import cv2
import numpy as np
from typing import List
from numpy.typing import NDArray

# --- Utility functions ---

def resize_frame(frame: NDArray[np.uint8], target_width: int) -> NDArray[np.uint8]:
    height, width = frame.shape[:2]
    aspect_ratio = height / width
    target_height = int(target_width * aspect_ratio)
    return cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_AREA)


def to_grayscale(frame: NDArray[np.uint8]) -> NDArray[np.uint8]:
    if len(frame.shape) == 2:
        return frame
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def normalize(frame: NDArray[np.uint8]) -> NDArray[np.float32]:
    return frame.astype(np.float32) / 255.0


def map_to_ascii(normalized_frame: NDArray[np.float32], ascii_chars: List[str]) -> List[str]:
    normalized_frame = np.clip(normalized_frame, 0.0, 1.0)
    num_chars = len(ascii_chars)
    indices = (normalized_frame * (num_chars - 1)).astype(int)
    return ["".join([ascii_chars[i] for i in row]) for row in indices]


# --- ASCII camera loop ---

ASCII_CHARS = ["@", "#", "S", "%", "?", "*", "+", ";", ":", ",", "."]  # darkest → lightest
TARGET_WIDTH = 60

cap = cv2.VideoCapture(0)

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = resize_frame(frame, TARGET_WIDTH)
        gray = to_grayscale(frame)
        normalized = normalize(gray)
        ascii_frame = map_to_ascii(normalized, ASCII_CHARS)

        print("\033[H\033[J", end="")  # clear console
        print("\n".join(ascii_frame))

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
