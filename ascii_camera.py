# ascii_camera.py
# Fixed: gamma correction, auto-contrast stretching, font aspect ratio compensation

import cv2
import numpy as np
from typing import List
from numpy.typing import NDArray

ASCII_CHARS = ["@", "#", "S", "%", "?", "*", "+", ";", ":", ",", ".", " "]  # darkest → lightest
TARGET_WIDTH = 80
FONT_ASPECT  = 0.5   # monospace chars are ~2x taller than wide — halve the height


# --- Utility functions ---

def resize_frame(frame: NDArray[np.uint8], target_width: int) -> NDArray[np.uint8]:
    height, width = frame.shape[:2]
    aspect_ratio = height / width
    # Compensate for monospace font aspect ratio so output isn't vertically squished
    target_height = int(target_width * aspect_ratio * FONT_ASPECT)
    return cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_AREA)


def to_grayscale(frame: NDArray[np.uint8]) -> NDArray[np.uint8]:
    if len(frame.shape) == 2:
        return frame
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def apply_gamma(frame: NDArray[np.uint8], gamma: float = 1.8) -> NDArray[np.uint8]:
    """Camera frames are typically gamma-encoded; linearising improves midtone detail."""
    lut = np.array([((i / 255.0) ** (1.0 / gamma)) * 255 for i in range(256)], dtype=np.uint8)
    return lut[frame]


def auto_stretch(frame: NDArray[np.uint8]) -> NDArray[np.float32]:
    """Stretch the histogram so the full character set is always utilised."""
    f = frame.astype(np.float32)
    lo, hi = f.min(), f.max()
    if hi == lo:
        return np.zeros_like(f)
    return (f - lo) / (hi - lo)


def apply_contrast(normalized: NDArray[np.float32], factor: float = 1.3) -> NDArray[np.float32]:
    """S-curve contrast boost around the midpoint."""
    adjusted = (normalized - 0.5) * factor + 0.5
    return np.clip(adjusted, 0.0, 1.0)


def map_to_ascii(normalized_frame: NDArray[np.float32], ascii_chars: List[str]) -> List[str]:
    num_chars = len(ascii_chars)
    indices = (normalized_frame * (num_chars - 1)).astype(int)
    indices = np.clip(indices, 0, num_chars - 1)
    return ["".join(ascii_chars[i] for i in row) for row in indices]


# --- ASCII camera loop ---

def main() -> None:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: could not open camera.")
        return

    print("Press Q to quit.\n")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Failed to grab frame.")
                break

            frame     = resize_frame(frame, TARGET_WIDTH)
            gray      = to_grayscale(frame)
            corrected = apply_gamma(gray)
            stretched = auto_stretch(corrected)
            contrasted = apply_contrast(stretched)
            ascii_rows = map_to_ascii(contrasted, ASCII_CHARS)

            print("\033[H\033[J", end="")   # clear terminal
            print("\n".join(ascii_rows))

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
