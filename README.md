# FaceDetection

Real-time face detection and recognition system using OpenCV. Runs on any webcam with CPU only — no GPU required.

## Features

- **Face Detection** — OpenCV DNN with SSD ResNet-10 Caffe model (accurate, no false positives)
- **Face Recognition** — LBPH (Local Binary Pattern Histogram), 30+ FPS on CPU
- **Face Enrollment** — Register faces with names (15 samples with data augmentation)
- **Manage Faces** — View/remove enrolled people
- **Video Recording** — Saves annotated output video
- **SQLite Logging** — All detections logged to database
- **Auto Model Download** — DNN model files downloaded automatically on first run

## Project Structure

```
FaceDetection/
├── fly_and_detect.py          # Main entry point
├── requirements.txt
├── .gitignore
│
├── core/
│   ├── face_detector.py       # DNN-based face detection + SQLite logging
│   └── face_recognizer.py     # LBPH face recognition (enroll & identify)
│
└── utils/
    ├── find_camera.py         # Find available camera indices
    └── test_camera.py         # Test camera feed
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Find Your Camera

```bash
python utils/find_camera.py
```

### 3. Run

```bash
python fly_and_detect.py
```

## Modes

| Mode | Description |
|------|-------------|
| 1. Face Detection | Detect all faces in live camera feed |
| 2. Enroll Faces | Register faces with names (15 samples) |
| 3. Face Recognition | Detect + identify enrolled people |
| 4. Manage Enrolled | View or remove enrolled people |

## Workflow

1. **First time** — Run Mode 2 to enroll your face (15 samples from different angles)
2. **After enrollment** — Run Mode 3 to recognize enrolled people
3. **Quick detection** — Run Mode 1 for face detection without recognition

## Keyboard Controls

| Key | Action |
|-----|--------|
| `q` | Quit |
| `s` | Save screenshot |
| `SPACE` | Capture sample (enrollment mode) |

## Output Files

| File | Description |
|------|-------------|
| `face_detections.db` | SQLite database with detection logs |
| `face_detection_output.mp4` | Annotated detection video |
| `face_recognition_output.mp4` | Annotated recognition video |
| `face_data.json` | Enrolled face metadata |
| `known_faces/` | Stored face images for recognition |

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Face Detection | OpenCV DNN — SSD ResNet-10 (Caffe) |
| Face Recognition | OpenCV LBPH Recognizer |
| Image Processing | CLAHE, GaussianBlur, data augmentation |
| Database | SQLite3 (Python built-in) |
| Language | Python 3 |

## Hardware Requirements

- Any webcam (built-in or USB)
- CPU only (no GPU needed)

## License

MIT License
