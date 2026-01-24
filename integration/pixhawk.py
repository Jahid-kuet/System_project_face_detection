"""
pixhawk.py
Complete Pixhawk + Detection System with All Advanced Features
"""

import cv2
import time
from datetime import datetime
from pymavlink import mavutil
import threading
import sqlite3

# Import from reorganized modules
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.detector import DroneObjectDetector
from features.tracking import ObjectTracker
from features.alerts import AlertSystem
from features.zones import DetectionZone
from features.heatmap import HeatmapGenerator


class PixhawkObjectDetection:
    """
    Complete integrated system for Pixhawk drones
    Includes: GPS tracking, alerts, zones, object tracking, heatmaps
    """
    
    def __init__(self, video_source, mavlink_connection, db_path="flight_data.db"):
        """
        Initialize complete detection system
        
        Args:
            video_source: Camera index (0, 1, 2) or RTSP URL
            mavlink_connection: COM port ('COM3') or connection string
            db_path: Database file path
        """
        self.video_source = video_source
        self.mavlink_connection = mavlink_connection
        self.detector = DroneObjectDetector(db_path=db_path)
        
        # Advanced features
        self.tracker = ObjectTracker(max_disappeared=30)
        self.alert_system = AlertSystem()
        self.detection_zone = DetectionZone()
        self.heatmap = None
        
        # Telemetry data
        self.current_telemetry = {
            'latitude': 0.0,
            'longitude': 0.0,
            'altitude': 0.0,
            'heading': 0.0,
            'ground_speed': 0.0,
            'battery_voltage': 0.0,
            'battery_remaining': 0,
            'flight_mode': 'UNKNOWN',
            'armed': False,
            'gps_fix': 0
        }
        
        # MAVLink connection
        self.master = None
        self.telemetry_thread = None
        self.running = False
        
        # Statistics
        self.stats = {
            'total_detections': 0,
            'detections_by_class': {},
            'alerts_sent': 0
        }
    
    def connect_mavlink(self):
        """Connect to Pixhawk via MAVLink"""
        try:
            print(f"Connecting to Pixhawk on {self.mavlink_connection}...")
            
            # For Windows COM port, use format: 'COMx'
            # For UDP: 'udp:127.0.0.1:14550'
            self.master = mavutil.mavlink_connection(
                self.mavlink_connection,
                baud=57600
            )
            
            print("Waiting for heartbeat...")
            self.master.wait_heartbeat()
            print(f"✓ Heartbeat received from system {self.master.target_system}")
            
            return True
            
        except Exception as e:
            print(f"✗ Failed to connect to Pixhawk: {e}")
            print("\nTroubleshooting:")
            print("1. Check COM port is correct")
            print("2. Make sure Mission Planner is CLOSED")
            print("3. Verify Holybro radio is connected")
            print("4. Check drone is powered on")
            return False
    
    def update_telemetry(self):
        """Continuously update telemetry data from Pixhawk"""
        while self.running:
            try:
                # Request data streams
                self.master.mav.request_data_stream_send(
                    self.master.target_system,
                    self.master.target_component,
                    mavutil.mavlink.MAV_DATA_STREAM_ALL,
                    4,  # Hz
                    1   # Start
                )
                
                # Read messages
                msg = self.master.recv_match(blocking=True, timeout=1)
                
                if msg:
                    msg_type = msg.get_type()
                    
                    # GPS Position
                    if msg_type == 'GLOBAL_POSITION_INT':
                        self.current_telemetry['latitude'] = msg.lat / 1e7
                        self.current_telemetry['longitude'] = msg.lon / 1e7
                        self.current_telemetry['altitude'] = msg.alt / 1000.0
                        self.current_telemetry['heading'] = msg.hdg / 100.0
                    
                    # GPS Status
                    elif msg_type == 'GPS_RAW_INT':
                        self.current_telemetry['gps_fix'] = msg.fix_type
                    
                    # Battery
                    elif msg_type == 'SYS_STATUS':
                        self.current_telemetry['battery_voltage'] = msg.voltage_battery / 1000.0
                        self.current_telemetry['battery_remaining'] = msg.battery_remaining
                    
                    # Flight mode
                    elif msg_type == 'HEARTBEAT':
                        self.current_telemetry['armed'] = msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED
                        mode = mavutil.mode_string_v10(msg)
                        self.current_telemetry['flight_mode'] = mode
                    
                    # Ground speed
                    elif msg_type == 'VFR_HUD':
                        self.current_telemetry['ground_speed'] = msg.groundspeed
                
            except Exception as e:
                if self.running:
                    print(f"Telemetry error: {e}")
                time.sleep(0.1)
    
    def create_telemetry_overlay(self, frame):
        """Add comprehensive telemetry overlay to frame"""
        overlay = frame.copy()
        
        # Semi-transparent background
        cv2.rectangle(overlay, (10, 10), (450, 220), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # GPS status color
        gps_color = (0, 255, 0) if self.current_telemetry['gps_fix'] >= 3 else (0, 165, 255)
        
        # Telemetry information
        y_offset = 30
        telemetry_lines = [
            (f"GPS: {self.current_telemetry['latitude']:.6f}, {self.current_telemetry['longitude']:.6f}", gps_color),
            (f"Altitude: {self.current_telemetry['altitude']:.1f}m", (0, 255, 0)),
            (f"Heading: {self.current_telemetry['heading']:.0f}° | Speed: {self.current_telemetry['ground_speed']:.1f} m/s", (0, 255, 0)),
            (f"Battery: {self.current_telemetry['battery_voltage']:.1f}V ({self.current_telemetry['battery_remaining']}%)", (0, 255, 255)),
            (f"Mode: {self.current_telemetry['flight_mode']} {'[ARMED]' if self.current_telemetry['armed'] else '[DISARMED]'}", 
             (0, 0, 255) if self.current_telemetry['armed'] else (128, 128, 128)),
            (f"Detections: {self.stats['total_detections']} | Alerts: {self.stats['alerts_sent']}", (255, 255, 0))
        ]
        
        for text, color in telemetry_lines:
            cv2.putText(frame, text, (15, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
            y_offset += 30
        
        return frame
    
    def setup_detection_zones(self, frame_width, frame_height):
        """Setup detection zones (can be customized)"""
        # Example: Center 80% of frame
        self.detection_zone.add_zone(
            "Center Zone",
            0.1, 0.1, 0.9, 0.9,  # Relative coordinates (0-1)
            frame_width, frame_height
        )
        print("✓ Detection zones configured")
    
    def start_detection(self, display=True, save_video=True, 
                       use_tracking=True, use_alerts=True,
                       use_zones=False, use_heatmap=True,
                       allowed_classes=None):
        """
        Start complete detection system
        
        Args:
            display: Show video window
            save_video: Save annotated video
            use_tracking: Enable object tracking
            use_alerts: Enable email alerts
            use_zones: Enable detection zones
            use_heatmap: Generate detection heatmap
            allowed_classes: List of classes to detect (None = all)
        """
        
        # Connect to Pixhawk
        if not self.connect_mavlink():
            print("\n⚠ WARNING: Continuing without telemetry")
            print("Detections will be saved without GPS data\n")
            use_telemetry = False
        else:
            use_telemetry = True
            # Start telemetry thread
            self.running = True
            self.telemetry_thread = threading.Thread(target=self.update_telemetry)
            self.telemetry_thread.daemon = True
            self.telemetry_thread.start()
            
            print("Waiting for GPS fix...")
            time.sleep(3)
            
            if self.current_telemetry['gps_fix'] < 3:
                print("⚠ No GPS fix yet (will update when available)")
        
        # Open video stream
        cap = cv2.VideoCapture(self.video_source)
        
        if not cap.isOpened():
            print(f"✗ Cannot open video source: {self.video_source}")
            self.running = False
            return
        
        # Get frame dimensions
        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30
        
        # Setup detection zones
        if use_zones:
            self.setup_detection_zones(frame_width, frame_height)
            zone_coords = self.detection_zone.zones[0] if self.detection_zone.zones else None
            if zone_coords:
                zone_coords = [zone_coords['x1'], zone_coords['y1'], 
                              zone_coords['x2'], zone_coords['y2']]
        else:
            zone_coords = None
        
        # Initialize heatmap
        if use_heatmap:
            self.heatmap = HeatmapGenerator(frame_width, frame_height)
        
        # Video writer
        if save_video:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter('flight_output.mp4', fourcc, fps, 
                                 (frame_width, frame_height))
        
        frame_num = 0
        start_time = datetime.now()
        
        print("\n" + "="*70)
        print("🚁 DRONE OBJECT DETECTION STARTED")
        print("="*70)
        print(f"Video Source: {self.video_source}")
        print(f"Tracking: {'ON' if use_tracking else 'OFF'}")
        print(f"Alerts: {'ON' if use_alerts else 'OFF'}")
        print(f"Zones: {'ON' if use_zones else 'OFF'}")
        print(f"Heatmap: {'ON' if use_heatmap else 'OFF'}")
        if allowed_classes:
            print(f"Detecting: {', '.join(allowed_classes)}")
        print("\nControls:")
        print("  'q' - Quit")
        print("  's' - Screenshot")
        print("  'h' - Toggle heatmap")
        print("="*70 + "\n")
        
        show_heatmap = False
        
        try:
            while self.running:
                ret, frame = cap.read()
                if not ret:
                    print("Stream ended or lost connection")
                    break
                
                # Process with object detection
                telemetry = self.current_telemetry if use_telemetry else None
                
                processed_frame, detections = self.detector.process_frame(
                    frame, frame_num,
                    confidence_threshold=0.5,
                    telemetry=telemetry,
                    detection_zone=zone_coords,
                    allowed_classes=allowed_classes
                )
                
                # Update statistics
                self.stats['total_detections'] += len(detections)
                for det in detections:
                    cls = det['class']
                    self.stats['detections_by_class'][cls] = \
                        self.stats['detections_by_class'].get(cls, 0) + 1
                
                # Object tracking
                if use_tracking and detections:
                    tracked_objects = self.tracker.update(detections)
                    processed_frame = self.tracker.draw_tracks(processed_frame)
                
                # Check alerts
                if use_alerts:
                    for detection in detections:
                        if self.alert_system.process_detection(detection, frame, telemetry):
                            self.stats['alerts_sent'] += 1
                
                # Add to heatmap
                if use_heatmap:
                    for detection in detections:
                        self.heatmap.add_detection(
                            detection['center'][0],
                            detection['center'][1],
                            weight=detection['confidence']
                        )
                
                # Draw zones
                if use_zones:
                    processed_frame = self.detection_zone.draw_zones(processed_frame)
                
                # Apply heatmap overlay if toggled
                if show_heatmap and use_heatmap:
                    processed_frame = self.heatmap.get_heatmap_overlay(processed_frame)
                
                # Add telemetry overlay
                if use_telemetry:
                    final_frame = self.create_telemetry_overlay(processed_frame)
                else:
                    final_frame = processed_frame
                
                # Add frame info
                info_text = f"Frame: {frame_num} | Current: {len(detections)} det"
                cv2.putText(final_frame, info_text,
                           (10, final_frame.shape[0] - 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                
                if save_video:
                    out.write(final_frame)
                
                if display:
                    cv2.imshow('Pixhawk Object Detection', final_frame)
                    key = cv2.waitKey(1) & 0xFF
                    
                    if key == ord('q'):
                        break
                    elif key == ord('s'):
                        screenshot_name = f"screenshot_{frame_num}.jpg"
                        cv2.imwrite(screenshot_name, final_frame)
                        print(f"✓ Screenshot saved: {screenshot_name}")
                    elif key == ord('h') and use_heatmap:
                        show_heatmap = not show_heatmap
                        print(f"Heatmap overlay: {'ON' if show_heatmap else 'OFF'}")
                
                frame_num += 1
                
                # Print status every 30 frames
                if frame_num % 30 == 0:
                    if use_telemetry:
                        print(f"Frame {frame_num} | GPS: {self.current_telemetry['latitude']:.6f}, "
                              f"{self.current_telemetry['longitude']:.6f} | "
                              f"Alt: {self.current_telemetry['altitude']:.1f}m | "
                              f"Total: {self.stats['total_detections']} det")
                    else:
                        print(f"Frame {frame_num} | Total: {self.stats['total_detections']} det")
        
        except KeyboardInterrupt:
            print("\n\nStopped by user")
        
        finally:
            # Cleanup
            self.running = False
            cap.release()
            if save_video:
                out.release()
            cv2.destroyAllWindows()
            
            if self.telemetry_thread:
                self.telemetry_thread.join(timeout=2)
            
            # Save heatmap
            if use_heatmap and self.heatmap.detection_count > 0:
                self.heatmap.save_heatmap("flight_heatmap.jpg")
            
            # Save session
            end_time = datetime.now()
            self.detector.save_session(start_time, end_time, frame_num, 
                                      self.stats['total_detections'], 
                                      str(self.video_source))
            
            # Print summary
            self.print_summary(start_time, end_time, frame_num)
    
    def print_summary(self, start_time, end_time, frame_count):
        """Print flight summary"""
        duration = (end_time - start_time).total_seconds()
        
        print("\n" + "="*70)
        print("FLIGHT SUMMARY")
        print("="*70)
        print(f"Duration: {duration:.1f} seconds")
        print(f"Frames Processed: {frame_count}")
        print(f"Total Detections: {self.stats['total_detections']}")
        print(f"Alerts Sent: {self.stats['alerts_sent']}")
        
        if self.stats['detections_by_class']:
            print("\nDetections by Class:")
            for cls, count in sorted(self.stats['detections_by_class'].items(), 
                                    key=lambda x: x[1], reverse=True):
                print(f"  {cls}: {count}")
        
        print(f"\nFinal Position:")
        print(f"  GPS: {self.current_telemetry['latitude']:.6f}, "
              f"{self.current_telemetry['longitude']:.6f}")
        print(f"  Altitude: {self.current_telemetry['altitude']:.1f}m")
        
        print(f"\nFiles Created:")
        print(f"  ✓ Database: {self.detector.db_path}")
        print(f"  ✓ Video: flight_output.mp4")
        if self.heatmap and self.heatmap.detection_count > 0:
            print(f"  ✓ Heatmap: flight_heatmap.jpg")
        print("="*70 + "\n")


if __name__ == "__main__":
    print("Pixhawk Integration Module")
    print("Import this in your main flight script")
