"""
face_detector.py
Face detection using OpenCV DNN (Caffe SSD model)
- Much more accurate than Haar cascade (no false detections)
- Fast on CPU
- Only requires opencv-contrib-python
"""

import cv2
import numpy as np
import sqlite3
import os
import urllib.request
from datetime import datetime


class FaceDetector:
    def __init__(self, db_path="face_detections.db", confidence=0.5):
        """Initialize face detector with DNN model and database"""
        self.db_path = db_path
        self.confidence_threshold = confidence

        # Setup DNN face detector
        self._init_dnn()

        # Setup database
        self._init_db()

    def _init_dnn(self):
        """Load OpenCV DNN face detector (Caffe SSD)"""
        model_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'models')
        os.makedirs(model_dir, exist_ok=True)

        self.prototxt = os.path.join(model_dir, 'deploy.prototxt')
        self.caffemodel = os.path.join(model_dir, 'res10_300x300_ssd_iter_140000.caffemodel')

        # Download model if missing
        if not os.path.exists(self.prototxt) or not os.path.exists(self.caffemodel):
            print("  DNN model not found. Downloading (~10MB)...")
            self._download_model()

        self.net = cv2.dnn.readNetFromCaffe(self.prototxt, self.caffemodel)
        print("  [OK] DNN face detector loaded")

    def _download_model(self):
        """Download DNN face detector model files"""
        prototxt_url = (
            "https://raw.githubusercontent.com/opencv/opencv/master/"
            "samples/dnn/face_detector/deploy.prototxt"
        )
        caffemodel_url = (
            "https://raw.githubusercontent.com/opencv/opencv_3rdparty/"
            "dnn_samples_face_detector_20170830/"
            "res10_300x300_ssd_iter_140000.caffemodel"
        )
        try:
            print("    deploy.prototxt ...")
            urllib.request.urlretrieve(prototxt_url, self.prototxt)
            print("    caffemodel ...")
            urllib.request.urlretrieve(caffemodel_url, self.caffemodel)
            print("    [OK] Download complete")
        except Exception as e:
            raise RuntimeError(
                f"Failed to download model: {e}\n"
                f"Please download manually:\n"
                f"  1. {prototxt_url}\n     -> {self.prototxt}\n"
                f"  2. {caffemodel_url}\n     -> {self.caffemodel}"
            )

    def _init_db(self):
        """Create database tables"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT, frame_number INTEGER,
            x INTEGER, y INTEGER, w INTEGER, h INTEGER,
            confidence REAL
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            start_time TEXT, end_time TEXT,
            total_frames INTEGER, total_detections INTEGER,
            source TEXT
        )''')
        conn.commit()
        conn.close()
        print(f"  [OK] Database: {self.db_path}")

    def detect_faces(self, frame, min_confidence=None):
        """
        Detect faces using DNN.

        Args:
            frame: BGR frame
            min_confidence: Override default threshold

        Returns:
            List of (x, y, w, h, confidence) tuples
        """
        if min_confidence is None:
            min_confidence = self.confidence_threshold

        h, w = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(
            cv2.resize(frame, (300, 300)), 1.0, (300, 300),
            (104.0, 177.0, 123.0)
        )
        self.net.setInput(blob)
        raw = self.net.forward()

        faces = []
        for i in range(raw.shape[2]):
            conf = raw[0, 0, i, 2]
            if conf < min_confidence:
                continue

            box = raw[0, 0, i, 3:7] * np.array([w, h, w, h])
            x1, y1, x2, y2 = box.astype("int")

            # Clamp to frame
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)

            fw, fh = x2 - x1, y2 - y1
            if fw < 20 or fh < 20:
                continue

            faces.append((x1, y1, fw, fh, float(conf)))

        return faces

    def process_frame(self, frame, frame_number, min_confidence=None):
        """
        Detect faces, draw bounding boxes, save to database.

        Returns:
            (annotated_frame, list_of_face_tuples)
        """
        faces = self.detect_faces(frame, min_confidence)

        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        ts = datetime.now().isoformat()

        for (x, y, w, h, conf) in faces:
            # Draw green box
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            label = f"Face {conf:.0%}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(frame, (x, y - th - 10), (x + tw, y), (0, 255, 0), -1)
            cv2.putText(frame, label, (x, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

            c.execute(
                "INSERT INTO detections (timestamp, frame_number, x, y, w, h, confidence) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ts, frame_number, x, y, w, h, conf)
            )

        conn.commit()
        conn.close()
        return frame, faces

    def save_session(self, start_time, end_time, total_frames, total_detections, source=""):
        """Save session info to database"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute(
            "INSERT INTO sessions (start_time, end_time, total_frames, total_detections, source) "
            "VALUES (?, ?, ?, ?, ?)",
            (start_time.isoformat(), end_time.isoformat(),
             total_frames, total_detections, source)
        )
        conn.commit()
        conn.close()
