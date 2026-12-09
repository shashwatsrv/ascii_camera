# ASCII Camera

Turn your webcam feed into live ASCII art: in the browser, or in your terminal.

**Live demo:** https://shashwatsrv.github.io/ascii_camera/

## Web version

Open the live demo (or `index.html` from a local web server), click **Start Camera** and allow camera access.

| Control | What it does |
| --- | --- |
| Width | Number of characters per line (40–160) |
| Contrast | Boosts the difference between light and dark |
| Brightness | Shifts the whole image lighter or darker |
| Charset | Detailed, Blocks, Simple or Binary character sets |
| Invert | Swaps light and dark |
| Color | Draws each character in the colour of its pixel |

Everything runs in your browser: video never leaves your device.

Browsers only allow camera access on secure pages, so the page must be served over HTTPS or from `localhost`. Opening the file directly works in most browsers; if it doesn't, serve the folder locally:

```bash
python -m http.server 8000
```

Then go to http://localhost:8000.

## Terminal version

Requires Python 3.9+ and a webcam.

```bash
pip install -r requirements.txt
```

```bash
python ascii_camera.py
```

Press **Q** (or Ctrl+C) to quit.

| Option | Default | Description |
| --- | --- | --- |
| `--width N` | 80 | Output width in characters |
| `--camera N` | 0 | Which camera to use, if you have more than one |
| `--invert` | off | Use on terminals with a light background |

Example:

```bash
python ascii_camera.py --width 120
```

Works on Windows (PowerShell, cmd, Windows Terminal), macOS and Linux.

## How it works

Each frame is shrunk to the target width, halving the height because terminal characters are about twice as tall as they are wide. It is converted to greyscale and stretched so the darkest and brightest pixels use the full range of characters. A contrast curve is then applied, and each pixel is mapped to a character: bright pixels get dense characters like `@` and `#`, dark pixels get sparse ones like `.` and spaces. The terminal version also applies gamma correction to bring out midtone detail.
