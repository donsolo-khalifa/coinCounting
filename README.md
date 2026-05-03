# Coin counting

Computer vision app that detects coins on an **A4 sheet** (for scale), classifies them by size, totals amounts per currency, and sends the totals to an **ESP32** over serial for display on a **16×2 I2C LCD**.

The repo has two parts:

| Part | Role |
|------|------|
| `coinCountingPython/` | Webcam capture, paper detection, perspective warp, contour-based coin classification, serial output |
| `coinCountingArduino/` | Reads two integers from serial (CFA and SAR totals) and shows them on the LCD |

## How it works

1. **Detection mode** — The camera looks for a quadrilateral with roughly A4 proportions. When the sheet is found, the outline is drawn and you confirm with a key press.
2. **Measurement mode** — The image is warped so the paper maps to a fixed pixel size (derived from A4 dimensions × `PIXEL_PER_MM_SCALE`). Contours are extracted; roughly circular shapes are matched against reference **pixel areas** in `coins.json`. Matching totals are accumulated per currency (currently **CFA** and **SAR**).
3. **Serial** — The CFA and SAR integer totals are sent to the board using the same **CvZone** serial framing as on the Arduino sketch (`SerialData`).

## Requirements

### Python

- Python 3.x  
- Packages: **OpenCV**, **NumPy**, **CvZone** (includes the serial helper used in code)

Install from the repo root:

```bash
pip install -r requirements.txt
```

### Arduino

- Board with hardware serial (sketch is written for use with CvZone’s serial protocol; example setup uses **9600** baud).  
- **LiquidCrystal_I2C** (LCD at address **0x27**, 16 columns × 2 rows — change in the sketch if your module differs).  
- **CvZone** Arduino library (must match the Python serial format).

### Hardware (typical)

- USB webcam  
- I2C LCD 16×2  
- Cables as needed for your board

## Configuration

Values that usually need tuning per machine live in `coinCountingPython/main.py`:

| Setting | Purpose |
|---------|---------|
| `cv2.VideoCapture(1)` | Camera index (`0` is often the default camera on Windows) |
| `SerialObject(portNo="COM9", baudRate=9600, …)` | Serial port and baud rate for your board |
| `PIXEL_PER_MM_SCALE`, `MIN_AREA` | Warp resolution and smallest contour to treat as a coin |

Coin definitions and thresholds are in **`coinCountingPython/coins.json`**: each coin has `name`, `value`, and **`area_pixels`** (reference contour area in the warped image). The classifier picks the closest match within **`CoinClassifier`**’s tolerance (default **200** in `coin_classifier.py`).

To support new coins or currencies, add entries under a currency key and extend the serial/display logic if you send more than two numbers.

## Running the Python app

From `coinCountingPython/`:

```bash
python main.py
```

### Controls

| Key | Action |
|-----|--------|
| **c** | Confirm detected paper → switch to measurement mode |
| **r** | Reset → back to paper detection (clears stored corners) |
| **q** | Quit |

## Arduino sketch

Open **`coinCountingArduino/coinCountingArduino.ino`** in the Arduino IDE (or your toolchain), select the correct board and port, install **LiquidCrystal_I2C** and **CvZone**, then upload.

The sketch expects **two** integers per CvZone update: CFA total, SAR total — aligned with `esp32.sendData([cfa_total, sar_total])` in `main.py`.

## Calibrating `coins.json`

Areas depend on camera distance, lens, and warp settings.

**[ObjectMeasure](https://github.com/donsolo-khalifa/ObjectMeasure)** is a related OpenCV + CvZone project that detects **A4 paper**, applies a **perspective warp** for a known pixel scale, then measures objects on that plane (rotated bounding boxes and real-world dimensions in centimeters). It uses the same overall pattern as this app—detection mode (`c`), measurement mode, reset (`r`), quit (`q`)—so you can reuse the **same camera index** and **`PIXEL_PER_MM_SCALE`** values as in `coinCountingPython/main.py`, place each coin on the calibrated sheet, and use its output (or add a quick contour-area print in that script) to derive **`area_pixels`** for `coins.json`.

You can also calibrate entirely inside this repo: in measurement mode, note contour areas (or temporarily log `pixel_area` in `main.py`) for known coins, then set `area_pixels` and adjust **`tolerance`** in `CoinClassifier` so correct coins win without cross-talk between denominations.

## Repository layout

```
coinCounting/
├── requirements.txt         # Python dependencies
├── coinCountingPython/
│   ├── main.py              # Entry point: capture, UI loop, serial
│   ├── coin_classifier.py   # JSON-driven area matching
│   ├── utils.py             # Helpers (diameter / mm² — optional paths)
│   └── coins.json           # Per-currency coin metadata
├── coinCountingArduino/
│   └── coinCountingArduino.ino
└── README.md
```



