# ascii_camera.py
# Live webcam feed rendered as ASCII art in the terminal.
# Gamma correction, auto-contrast stretching, font aspect ratio compensation.

import argparse
import os
import sys
from typing import List, Optional

import cv2
import numpy as np
from numpy.typing import NDArray

if os.name == "nt":
    import msvcrt
else:
    import select
    import termios
    import tty

# Ordered darkest pixel → lightest pixel. Most terminals are light text on a
# dark background, so dark pixels get sparse characters and bright pixels dense
# ones. Use --invert for light-background terminals.
ASCII_CHARS = [" ", ".", ",", ":", ";", "+", "*", "?", "%", "S", "#", "@"]
TARGET_WIDTH = 80
FONT_ASPECT  = 0.5   # monospace chars are ~2x taller than wide — halve the height

CURSOR_HOME  = "\033[H"
CLEAR_SCREEN = "\033[2J"
HIDE_CURSOR  = "\033[?25l"
SHOW_CURSOR  = "\033[?25h"


# --- Utility functions ---

def resize_frame(frame: NDArray[np.uint8], target_width: int) -> NDArray[np.uint8]:
    height, width = frame.shape[:2]
    aspect_ratio = height / width
    # Compensate for monospace font aspect ratio so output isn't vertically squished
    target_height = max(1, int(target_width * aspect_ratio * FONT_ASPECT))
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


# --- Terminal setup ---

def enable_windows_ansi() -> None:
    """Turn on escape-code support in the Windows console.

    The classic console (conhost, used by PowerShell 5.1 and cmd) prints
    escape codes such as cursor-home as literal text unless the program
    enables virtual terminal processing. Windows Terminal already has it on.
    """
    if os.name != "nt":
        return
    import ctypes
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
    mode = ctypes.c_uint32()
    if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING)


# --- Keyboard input ---

class KeyReader:
    """Non-blocking single-key reads from the terminal.

    cv2.waitKey only sees keys typed into an OpenCV window, and this program
    never opens one, so keys are read from the terminal directly. While active,
    the terminal is in cbreak mode (no Enter needed, Ctrl+C still works).
    """

    def __init__(self) -> None:
        self._fd: Optional[int] = None
        self._old_attrs: Optional[list] = None

    def __enter__(self) -> "KeyReader":
        if os.name != "nt" and sys.stdin.isatty():
            self._fd = sys.stdin.fileno()
            self._old_attrs = termios.tcgetattr(self._fd)
            tty.setcbreak(self._fd)
        return self

    def __exit__(self, *exc: object) -> None:
        if self._fd is not None and self._old_attrs is not None:
            termios.tcsetattr(self._fd, termios.TCSADRAIN, self._old_attrs)

    def read_key(self) -> Optional[str]:
        """Return a pressed key, or None if no key is waiting."""
        if os.name == "nt":
            return msvcrt.getwch() if msvcrt.kbhit() else None
        if self._fd is None:
            return None
        ready, _, _ = select.select([self._fd], [], [], 0)
        if ready:
            return os.read(self._fd, 1).decode(errors="ignore")
        return None


# --- ASCII camera loop ---

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live webcam feed as ASCII art in the terminal.")
    parser.add_argument("--width", type=int, default=TARGET_WIDTH,
                        help=f"output width in characters (default {TARGET_WIDTH})")
    parser.add_argument("--camera", type=int, default=0,
                        help="camera index (default 0)")
    parser.add_argument("--invert", action="store_true",
                        help="invert brightness, for terminals with a light background")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    chars = ASCII_CHARS[::-1] if args.invert else ASCII_CHARS

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print("Error: could not open camera.")
        return

    enable_windows_ansi()
    print("Press Q to quit.")

    try:
        with KeyReader() as keys:
            sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
            while True:
                key = keys.read_key()
                if key and key.lower() == "q":
                    break

                ret, frame = cap.read()
                if not ret:
                    print("Failed to grab frame.")
                    break

                frame      = resize_frame(frame, args.width)
                gray       = to_grayscale(frame)
                corrected  = apply_gamma(gray)
                stretched  = auto_stretch(corrected)
                contrasted = apply_contrast(stretched)
                ascii_rows = map_to_ascii(contrasted, chars)

                # Redraw in place instead of clearing every frame, to avoid flicker
                sys.stdout.write(CURSOR_HOME + "\n".join(ascii_rows))
                sys.stdout.flush()
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        sys.stdout.write(SHOW_CURSOR + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
