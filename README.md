# DroneDetection

A complete object detection system for drone video feeds with Pixhawk integration, GPS tracking, and advanced features.

##  Project Structure

```
DroneDetection/
├── fly_and_detect.py          # Main entry point - run this to start detection
├── README.md                   # This file
│
├── core/                       # Core detection engine
│   ├── __init__.py
│   └── detector.py            # DroneObjectDetector class
│
├── features/                   # Advanced features
│   ├── __init__.py
│   ├── tracking.py            # Object tracking across frames
│   ├── alerts.py              # Email alert system
│   ├── zones.py               # Detection zone management
│   └── heatmap.py             # Heatmap generation
│
├── integration/                # Hardware integration
│   ├── __init__.py
│   └── pixhawk.py             # Pixhawk/MAVLink integration
│
├── analysis/                   # Data analysis tools
│   ├── __init__.py
│   └── database_viewer.py     # Database analytics & visualization
│
└── utils/                      # Utility scripts
    ├── __init__.py
    ├── find_camera.py         # Find USB camera index
    ├── test_camera.py         # Test camera feed
    ├── view_results.py        # View detection results
    ├── export_kml.py          # Export to Google Earth
    ├── analysis_report.py     # Generate PDF reports
    └── configure_alerts.py    # Setup email alerts
```

##  Quick Start

### 1. Find Your Camera
```bash
python utils/find_camera.py
```

### 2. Test Camera
```bash
python utils/test_camera.py
```

### 3. Configure Settings
Edit `fly_and_detect.py` and update:
- `VIDEO_SOURCE` - Your camera index (from step 1)
- `COM_PORT` - Your Holybro radio COM port

### 4. Run Detection
```bash
python fly_and_detect.py
```

##  Post-Flight Analysis

### View Results
```bash
python utils/view_results.py
```

### Export to Google Earth
```bash
python utils/export_kml.py
```

### Generate PDF Report
```bash
python utils/analysis_report.py
```

##  Configuration

### Email Alerts
```bash
python utils/configure_alerts.py
```

### Detection Settings
Edit `fly_and_detect.py`:

| Setting | Description |
|---------|-------------|
| `VIDEO_SOURCE` | Camera index (0, 1, 2) or RTSP URL |
| `COM_PORT` | Telemetry radio COM port |
| `CONFIDENCE_THRESHOLD` | Detection confidence (0.0-1.0) |
| `USE_OBJECT_TRACKING` | Track objects across frames |
| `USE_EMAIL_ALERTS` | Send email alerts |
| `USE_DETECTION_ZONES` | Limit detection area |
| `USE_HEATMAP` | Generate detection heatmap |
| `ALLOWED_CLASSES` | Filter specific object types |

##  Dependencies

```bash
pip install ultralytics opencv-python pymavlink pandas matplotlib numpy openpyxl
```

##  Keyboard Controls (During Detection)

| Key | Action |
|-----|--------|
| `q` | Quit detection |
| `s` | Save screenshot |
| `h` | Toggle heatmap overlay |

##  Output Files

After each flight, the following files are created:

- `flight_YYYYMMDD_HHMMSS.db` - SQLite database with all detections
- `flight_output.mp4` - Annotated video recording
- `flight_heatmap.jpg` - Detection heatmap image
- `alert_screenshots/` - Screenshots from email alerts

##  Hardware Requirements

- USB Video Capture Card
- VRX (Video Receiver)
- Holybro SiK Radio (for telemetry)
- Pixhawk-compatible flight controller

##  License

MIT License
