"""
detector.py
Core object detection engine with database storage
"""

import cv2
import numpy as np
from ultralytics import YOLO
import sqlite3
from datetime import datetime
import json


class DroneObjectDetector:
    def __init__(self, db_path="drone_detections.db", model_path="yolov8n.pt"):
        """Initialize the detector with database and model"""
        self.db_path = db_path
        self.model = YOLO(model_path)
        self.setup_database()
        
    def setup_database(self):
        """Create database and tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                frame_number INTEGER,
                object_class TEXT,
                confidence REAL,
                bbox_x1 REAL,
                bbox_y1 REAL,
                bbox_x2 REAL,
                bbox_y2 REAL,
                center_x REAL,
                center_y REAL,
                area REAL,
                latitude REAL DEFAULT 0,
                longitude REAL DEFAULT 0,
                altitude REAL DEFAULT 0,
                heading REAL DEFAULT 0,
                ground_speed REAL DEFAULT 0,
                battery_voltage REAL DEFAULT 0,
                flight_mode TEXT DEFAULT 'UNKNOWN'
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TEXT,
                end_time TEXT,
                total_frames INTEGER,
                total_detections INTEGER,
                video_source TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        print(f"✓ Database initialized: {self.db_path}")
    
    def save_detection(self, frame_num, detection_data, telemetry=None):
        """Save a single detection to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Add telemetry data if available
        if telemetry:
            cursor.execute('''
                INSERT INTO detections 
                (timestamp, frame_number, object_class, confidence, 
                 bbox_x1, bbox_y1, bbox_x2, bbox_y2, center_x, center_y, area,
                 latitude, longitude, altitude, heading, ground_speed, 
                 battery_voltage, flight_mode)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                detection_data['timestamp'],
                frame_num,
                detection_data['class'],
                detection_data['confidence'],
                detection_data['bbox'][0],
                detection_data['bbox'][1],
                detection_data['bbox'][2],
                detection_data['bbox'][3],
                detection_data['center'][0],
                detection_data['center'][1],
                detection_data['area'],
                telemetry['latitude'],
                telemetry['longitude'],
                telemetry['altitude'],
                telemetry['heading'],
                telemetry['ground_speed'],
                telemetry['battery_voltage'],
                telemetry['flight_mode']
            ))
        else:
            cursor.execute('''
                INSERT INTO detections 
                (timestamp, frame_number, object_class, confidence, 
                 bbox_x1, bbox_y1, bbox_x2, bbox_y2, center_x, center_y, area)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                detection_data['timestamp'],
                frame_num,
                detection_data['class'],
                detection_data['confidence'],
                detection_data['bbox'][0],
                detection_data['bbox'][1],
                detection_data['bbox'][2],
                detection_data['bbox'][3],
                detection_data['center'][0],
                detection_data['center'][1],
                detection_data['area']
            ))
        
        conn.commit()
        conn.close()
    
    def process_frame(self, frame, frame_num, confidence_threshold=0.5, 
                     telemetry=None, detection_zone=None, allowed_classes=None):
        """
        Process a single frame and return detections
        
        Args:
            frame: Video frame
            frame_num: Frame number
            confidence_threshold: Minimum confidence to accept detection
            telemetry: Dictionary with GPS and flight data
            detection_zone: List [x1, y1, x2, y2] to limit detection area
            allowed_classes: List of class names to detect (None = all)
        """
        # Apply detection zone if specified
        if detection_zone:
            x1, y1, x2, y2 = detection_zone
            roi = frame[y1:y2, x1:x2]
            results = self.model(roi, conf=confidence_threshold)
        else:
            results = self.model(frame, conf=confidence_threshold)
        
        detections = []
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # Extract box coordinates
                x1_box, y1_box, x2_box, y2_box = box.xyxy[0].cpu().numpy()
                
                # Adjust coordinates if using detection zone
                if detection_zone:
                    x1_box += detection_zone[0]
                    y1_box += detection_zone[1]
                    x2_box += detection_zone[0]
                    y2_box += detection_zone[1]
                
                conf = float(box.conf[0].cpu().numpy())
                cls = int(box.cls[0].cpu().numpy())
                class_name = self.model.names[cls]
                
                # Filter by allowed classes
                if allowed_classes and class_name not in allowed_classes:
                    continue
                
                # Calculate center and area
                center_x = (x1_box + x2_box) / 2
                center_y = (y1_box + y2_box) / 2
                area = (x2_box - x1_box) * (y2_box - y1_box)
                
                detection_data = {
                    'timestamp': datetime.now().isoformat(),
                    'class': class_name,
                    'confidence': conf,
                    'bbox': [float(x1_box), float(y1_box), float(x2_box), float(y2_box)],
                    'center': [float(center_x), float(center_y)],
                    'area': float(area)
                }
                
                detections.append(detection_data)
                self.save_detection(frame_num, detection_data, telemetry)
                
                # Draw on frame
                color = (0, 255, 0)  # Green
                cv2.rectangle(frame, (int(x1_box), int(y1_box)), 
                            (int(x2_box), int(y2_box)), color, 2)
                
                label = f"{class_name}: {conf:.2f}"
                cv2.putText(frame, label, (int(x1_box), int(y1_box)-10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        # Draw detection zone if specified
        if detection_zone:
            x1, y1, x2, y2 = detection_zone
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(frame, "Detection Zone", (x1+5, y1+20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        
        return frame, detections
    
    def process_video_file(self, video_path, display=True, save_output=True):
        """Process a pre-recorded video file"""
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            print(f"✗ Error: Cannot open video {video_path}")
            return
        
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        if save_output:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter('output_detected.mp4', fourcc, fps, (width, height))
        
        frame_num = 0
        total_detections = 0
        start_time = datetime.now()
        
        print("Processing video...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            processed_frame, detections = self.process_frame(frame, frame_num)
            total_detections += len(detections)
            
            info_text = f"Frame: {frame_num} | Detections: {len(detections)}"
            cv2.putText(processed_frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
            
            if save_output:
                out.write(processed_frame)
            
            if display:
                cv2.imshow('Drone Object Detection', processed_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            frame_num += 1
            
            if frame_num % 30 == 0:
                print(f"Processed {frame_num} frames, {total_detections} total detections")
        
        cap.release()
        if save_output:
            out.release()
        cv2.destroyAllWindows()
        
        self.save_session(start_time, datetime.now(), frame_num, 
                         total_detections, video_path)
        
        print(f"\n✓ Processing complete!")
        print(f"Total frames: {frame_num}")
        print(f"Total detections: {total_detections}")
    
    def process_live_stream(self, stream_url, display=True):
        """Process live video stream"""
        cap = cv2.VideoCapture(stream_url)
        
        if not cap.isOpened():
            print(f"✗ Error: Cannot connect to stream {stream_url}")
            return
        
        frame_num = 0
        total_detections = 0
        start_time = datetime.now()
        
        print("✓ Connected to live stream")
        print("Press 'q' to quit")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Stream ended or lost connection")
                break
            
            processed_frame, detections = self.process_frame(frame, frame_num)
            total_detections += len(detections)
            
            info_text = f"LIVE | Frame: {frame_num} | Detections: {len(detections)}"
            cv2.putText(processed_frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            if display:
                cv2.imshow('Live Drone Detection', processed_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            frame_num += 1
        
        cap.release()
        cv2.destroyAllWindows()
        
        self.save_session(start_time, datetime.now(), frame_num, 
                         total_detections, str(stream_url))
    
    def save_session(self, start_time, end_time, total_frames, 
                    total_detections, video_source):
        """Save session information"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO sessions 
            (start_time, end_time, total_frames, total_detections, video_source)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            start_time.isoformat(),
            end_time.isoformat(),
            total_frames,
            total_detections,
            video_source
        ))
        
        conn.commit()
        conn.close()


if __name__ == "__main__":
    print("Drone Detection Core Module")
    print("Import this module in your main script")
