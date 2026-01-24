"""
alerts.py
Email alert system for object detections
"""

import cv2
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from collections import defaultdict
import json
import time
import os


class AlertSystem:
    """Send email alerts for specific detections"""
    
    def __init__(self, config_file="alert_config.json"):
        self.config_file = config_file
        self.load_config()
        self.alert_history = defaultdict(float)
        self.screenshots_dir = "alert_screenshots"
        os.makedirs(self.screenshots_dir, exist_ok=True)
    
    def load_config(self):
        """Load alert configuration"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        else:
            self.config = {
                'email': {
                    'enabled': False,
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'sender': 'your_email@gmail.com',
                    'password': 'your_app_password',
                    'recipients': ['recipient@example.com']
                },
                'alerts': {
                    'person': {
                        'enabled': True,
                        'min_confidence': 0.7,
                        'cooldown': 60
                    },
                    'car': {
                        'enabled': True,
                        'min_confidence': 0.6,
                        'cooldown': 30
                    },
                    'dog': {
                        'enabled': True,
                        'min_confidence': 0.7,
                        'cooldown': 45
                    }
                }
            }
            self.save_config()
    
    def save_config(self):
        """Save current configuration"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)
        print(f"✓ Alert config saved: {self.config_file}")
    
    def check_alert(self, detection, telemetry=None):
        """Check if detection should trigger alert"""
        class_name = detection['class']
        
        if class_name not in self.config['alerts']:
            return False
        
        alert_config = self.config['alerts'][class_name]
        
        if not alert_config['enabled']:
            return False
        
        if detection['confidence'] < alert_config['min_confidence']:
            return False
        
        current_time = time.time()
        last_alert = self.alert_history.get(class_name, 0)
        
        if current_time - last_alert < alert_config['cooldown']:
            return False
        
        self.alert_history[class_name] = current_time
        return True
    
    def send_email_alert(self, detection, frame, telemetry=None):
        """Send email alert with screenshot"""
        if not self.config['email']['enabled']:
            print("⚠ Email alerts disabled in config")
            return
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.config['email']['sender']
            msg['To'] = ', '.join(self.config['email']['recipients'])
            msg['Subject'] = f"🚁 Drone Alert: {detection['class'].upper()} Detected"
            
            body = f"""
DRONE OBJECT DETECTION ALERT

Object: {detection['class']}
Confidence: {detection['confidence']:.1%}
Time: {detection['timestamp']}
"""
            
            if telemetry:
                body += f"""
Location: {telemetry['latitude']:.6f}, {telemetry['longitude']:.6f}
Altitude: {telemetry['altitude']:.1f}m
Speed: {telemetry['ground_speed']:.1f} m/s
Heading: {telemetry['heading']:.0f}°
Battery: {telemetry['battery_voltage']:.1f}V
Flight Mode: {telemetry['flight_mode']}
"""
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach screenshot
            screenshot_path = os.path.join(self.screenshots_dir, 
                                          f"alert_{int(time.time())}.jpg")
            cv2.imwrite(screenshot_path, frame)
            
            with open(screenshot_path, 'rb') as f:
                img = MIMEImage(f.read())
                img.add_header('Content-Disposition', 'attachment', 
                              filename=os.path.basename(screenshot_path))
                msg.attach(img)
            
            server = smtplib.SMTP(self.config['email']['smtp_server'], 
                                 self.config['email']['smtp_port'])
            server.starttls()
            server.login(self.config['email']['sender'], 
                        self.config['email']['password'])
            server.send_message(msg)
            server.quit()
            
            print(f"✓ Email alert sent: {detection['class']}")
            
        except Exception as e:
            print(f"✗ Failed to send email: {e}")
    
    def process_detection(self, detection, frame, telemetry=None):
        """Process detection and send alert if needed"""
        if self.check_alert(detection, telemetry):
            self.send_email_alert(detection, frame, telemetry)
            return True
        return False


if __name__ == "__main__":
    print("Alert System Module")
    alert_system = AlertSystem()
    print("\nDefault alert_config.json created")
    print("Edit this file to configure email alerts")
