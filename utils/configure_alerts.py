"""
configure_alerts.py - Setup and configure email alerts for detection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from features.alerts import AlertSystem
import json

print("\n" + "="*70)
print("EMAIL ALERT CONFIGURATION")
print("="*70 + "\n")

alert_system = AlertSystem()

print("Current configuration loaded from: alert_config.json")
print("\nConfigure email settings:")

alert_system.config['email']['enabled'] = \
    input("Enable email alerts? (yes/no): ").lower() == 'yes'

if alert_system.config['email']['enabled']:
    alert_system.config['email']['smtp_server'] = \
        input("SMTP server (default: smtp.gmail.com): ") or 'smtp.gmail.com'
    
    alert_system.config['email']['smtp_port'] = \
        int(input("SMTP port (default: 587): ") or 587)
    
    alert_system.config['email']['sender'] = \
        input("Your email address: ")
    
    print("\n⚠ For Gmail, use App Password, not regular password")
    print("Create at: https://myaccount.google.com/apppasswords")
    alert_system.config['email']['password'] = \
        input("Email password (or app password): ")
    
    recipients = input("Recipient emails (comma-separated): ")
    alert_system.config['email']['recipients'] = \
        [email.strip() for email in recipients.split(',')]
    
    print("\nConfigure which objects trigger alerts:")
    
    for obj_class in ['person', 'car', 'dog', 'bicycle']:
        enabled = input(f"Alert for '{obj_class}'? (yes/no): ").lower() == 'yes'
        
        if enabled and obj_class not in alert_system.config['alerts']:
            alert_system.config['alerts'][obj_class] = {}
        
        if obj_class in alert_system.config['alerts']:
            alert_system.config['alerts'][obj_class]['enabled'] = enabled
            
            if enabled:
                conf = input(f"  Minimum confidence for {obj_class} (0-1, default 0.7): ")
                alert_system.config['alerts'][obj_class]['min_confidence'] = \
                    float(conf) if conf else 0.7
                
                cooldown = input(f"  Alert cooldown for {obj_class} (seconds, default 60): ")
                alert_system.config['alerts'][obj_class]['cooldown'] = \
                    int(cooldown) if cooldown else 60

alert_system.save_config()

print("\n✓ Configuration saved!")
print("\nTest email (optional):")
if input("Send test email? (yes/no): ").lower() == 'yes':
    import cv2
    import numpy as np
    
    test_detection = {
        'class': 'person',
        'confidence': 0.85,
        'timestamp': '2025-01-25T14:30:00'
    }
    
    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(test_frame, "TEST ALERT", (200, 240),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    alert_system.send_email_alert(test_detection, test_frame)
    print("Check your email!")
