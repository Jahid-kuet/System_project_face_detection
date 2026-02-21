"""
face_recognizer.py
Face recognition using OpenCV LBPH (Local Binary Pattern Histogram)
- Fast: runs at 30+ FPS on CPU
- Only requires opencv-contrib-python (no dlib, no face_recognition)
- Stores face images + JSON metadata for persistence
"""

import cv2
import os
import json
import shutil
import numpy as np
from core.face_detector import FaceDetector


class FaceRecognizer:
    def __init__(self, faces_dir="known_faces", data_file="face_data.json"):
        """
        Initialize face recognizer

        Args:
            faces_dir: Directory to store face images
            data_file: JSON file for label map and face paths
        """
        self.faces_dir = faces_dir
        self.data_file = data_file

        # DNN face detector (shared, accurate)
        self.detector = FaceDetector(confidence=0.5)

        # LBPH recognizer — tuned for better accuracy
        self.recognizer = cv2.face.LBPHFaceRecognizer_create(
            radius=1, neighbors=8, grid_x=8, grid_y=8, threshold=120.0
        )

        # CLAHE for better lighting normalization
        self.clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

        # label_id -> name mapping
        self.label_map = {}    # {0: "Alice", 1: "Bob"}
        self.known_faces = {}  # {"Alice": ["path1.jpg", ...], "Bob": [...]}
        self.is_trained = False

        os.makedirs(self.faces_dir, exist_ok=True)
        self._load_data()

    def _load_data(self):
        """Load label map and train recognizer from saved face images"""
        if os.path.exists(self.data_file):
            with open(self.data_file, 'r') as f:
                data = json.load(f)
                self.label_map = {int(k): v for k, v in data.get('label_map', {}).items()}
                self.known_faces = data.get('known_faces', {})
        self._train()

    def _save_data(self):
        """Save label map and known faces list to JSON"""
        data = {
            'label_map': {str(k): v for k, v in self.label_map.items()},
            'known_faces': self.known_faces
        }
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)

    def _get_label_id(self, name):
        """Get or create numeric label for a name"""
        for lid, n in self.label_map.items():
            if n == name:
                return lid
        new_id = max(self.label_map.keys(), default=-1) + 1
        self.label_map[new_id] = name
        return new_id

    def _prepare_face(self, frame, face_rect):
        """Extract face with padding, normalize lighting via CLAHE"""
        x, y, w, h = face_rect[:4]
        fh, fw = frame.shape[:2]

        # Add 30% padding around face for more context
        pad_w = int(w * 0.3)
        pad_h = int(h * 0.3)
        x1 = max(0, x - pad_w)
        y1 = max(0, y - pad_h)
        x2 = min(fw, x + w + pad_w)
        y2 = min(fh, y + h + pad_h)

        face = frame[y1:y2, x1:x2]
        if face.size == 0:
            return None

        gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (200, 200))
        # CLAHE gives much better lighting normalization than equalizeHist
        gray = self.clahe.apply(gray)
        # Light Gaussian blur to reduce noise
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        return gray

    def _augment(self, img):
        """Create augmented versions of a face image for better training"""
        augmented = [img]

        # Horizontal flip
        augmented.append(cv2.flip(img, 1))

        # Slightly brighter
        bright = cv2.convertScaleAbs(img, alpha=1.2, beta=20)
        augmented.append(bright)

        # Slightly darker
        dark = cv2.convertScaleAbs(img, alpha=0.8, beta=-20)
        augmented.append(dark)

        return augmented

    def _train(self):
        """Train LBPH recognizer from saved face images + augmented versions"""
        faces = []
        labels = []

        for name, img_paths in self.known_faces.items():
            label_id = self._get_label_id(name)
            for path in img_paths:
                if os.path.exists(path):
                    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                    if img is not None:
                        img = cv2.resize(img, (200, 200))
                        img = self.clahe.apply(img)
                        # Add original + augmented versions
                        for aug_img in self._augment(img):
                            faces.append(aug_img)
                            labels.append(label_id)

        if len(faces) >= 1:
            self.recognizer = cv2.face.LBPHFaceRecognizer_create(
                radius=1, neighbors=8, grid_x=8, grid_y=8, threshold=120.0
            )
            self.recognizer.train(faces, np.array(labels))
            self.is_trained = True
            count = len(self.known_faces)
            print(f"  [OK] Trained on {len(faces)} image(s) ({count} person(s), with augmentation)")
        else:
            self.is_trained = False
            print("  [--] No face data to train on yet")

    def enroll_face(self, frame, name):
        """
        Detect the largest face in frame and enroll it under name.

        Returns True if successful, False if no face found.
        """
        faces = self.detector.detect_faces(frame)
        if not faces:
            print("    No face detected! Look at the camera.")
            return False

        # Take largest face
        faces.sort(key=lambda f: f[2] * f[3], reverse=True)
        x, y, w, h = faces[0][:4]

        face_gray = self._prepare_face(frame, (x, y, w, h))
        if face_gray is None:
            print("    Failed to extract face.")
            return False

        # Save face image
        person_dir = os.path.join(self.faces_dir, name)
        os.makedirs(person_dir, exist_ok=True)
        count = len(os.listdir(person_dir))
        img_path = os.path.join(person_dir, f"{count}.jpg")
        cv2.imwrite(img_path, face_gray)

        # Update records
        if name not in self.known_faces:
            self.known_faces[name] = []
        self.known_faces[name].append(img_path)

        self._save_data()
        self._train()

        print(f"    Saved sample for '{name}' -> {img_path}")
        return True

    def recognize_faces(self, frame):
        """
        Detect and recognize all faces in frame.

        Returns:
            List of {'name', 'confidence', 'box': (x,y,w,h)}
        """
        faces = self.detector.detect_faces(frame)
        results = []

        for (x, y, w, h, det_conf) in faces:
            name = "Unknown"
            confidence = 0.0

            if self.is_trained:
                face_gray = self._prepare_face(frame, (x, y, w, h))
                if face_gray is not None:
                    try:
                        label_id, distance = self.recognizer.predict(face_gray)
                        # LBPH: lower distance = better match
                        # threshold=120 set in recognizer, but double-check here
                        if distance < 120 and label_id in self.label_map:
                            name = self.label_map[label_id]
                            confidence = max(0, min(100, 100 - distance * 0.7))
                        else:
                            name = "Unknown"
                            confidence = 0.0
                    except cv2.error:
                        pass

            results.append({
                'name': name,
                'confidence': confidence,
                'box': (x, y, w, h),
                'detection_conf': det_conf
            })

        return results

    def draw_results(self, frame, results):
        """Draw recognition results on frame"""
        for r in results:
            x, y, w, h = r['box']

            if r['name'] != "Unknown":
                color = (0, 255, 0)  # Green for known
                label = f"{r['name']} ({r['confidence']:.0f}%)"
            else:
                color = (0, 0, 255)  # Red for unknown
                label = "Unknown"

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

            # Label background
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(frame, (x, y - th - 10), (x + tw, y), color, -1)
            cv2.putText(frame, label, (x, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        return frame

    def list_enrolled(self):
        """Print all enrolled people"""
        if not self.known_faces:
            print("\n  No faces enrolled yet.")
            return

        print(f"\n  Enrolled people ({len(self.known_faces)}):")
        for name, paths in self.known_faces.items():
            valid = sum(1 for p in paths if os.path.exists(p))
            print(f"    - {name}: {valid} sample(s)")

    def remove_person(self, name):
        """Remove a person's face data"""
        if name not in self.known_faces:
            print(f"  '{name}' not found.")
            return

        # Remove images
        person_dir = os.path.join(self.faces_dir, name)
        if os.path.exists(person_dir):
            shutil.rmtree(person_dir)

        # Remove from data
        del self.known_faces[name]
        self.label_map = {k: v for k, v in self.label_map.items() if v != name}

        self._save_data()
        self._train()
        print(f"  Removed '{name}'")
