"""
fly_and_detect.py
Main script to run complete detection system during flight

BEFORE RUNNING:
1. Drone battery connected and powered on
2. VRX receiver on and showing video
3. USB capture card connected to PC
4. Holybro SiK radio plugged into USB
5. Mission Planner CLOSED
6. Configure settings below
"""

from integration.pixhawk import PixhawkObjectDetection
from datetime import datetime
import sys

print("\n" + "="*70)
print("     🚁 COMPLETE DRONE OBJECT DETECTION SYSTEM 🚁")
print("="*70 + "\n")

# ========================================================================
# ⚠️ CONFIGURE THESE SETTINGS FOR YOUR SETUP
# ========================================================================

# VIDEO SOURCE
# Option 1: USB Capture Card (most common)
VIDEO_SOURCE = 1  # Change to your camera index (0, 1, 2, etc.)

# Option 2: RTSP stream (if using Raspberry Pi companion)
# VIDEO_SOURCE = "rtsp://192.168.1.100:8554/drone"

# TELEMETRY CONNECTION
# Your Holybro SiK radio COM port
COM_PORT = 'COM3'  # Change to your actual COM port (COM3, COM5, etc.)

# DATABASE FILENAME
# Creates unique database for each flight
DB_NAME = f"flight_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"

# DETECTION SETTINGS
CONFIDENCE_THRESHOLD = 0.5  # 0.0 to 1.0 (higher = fewer false positives)

# FEATURE TOGGLES
USE_OBJECT_TRACKING = True   # Track same objects across frames
USE_EMAIL_ALERTS = False     # Send email alerts (configure alert_config.json first)
USE_DETECTION_ZONES = False  # Limit detection to specific areas
USE_HEATMAP = True           # Generate detection heatmap

# FILTER BY OBJECT CLASS (None = detect all 80 classes)
# Examples:
# ALLOWED_CLASSES = None  # Detect everything
# ALLOWED_CLASSES = ['person', 'car', 'truck']  # Only these objects
# ALLOWED_CLASSES = ['person']  # Only people
ALLOWED_CLASSES = None

# VIDEO RECORDING
SAVE_VIDEO = True   # Save annotated video
DISPLAY_VIDEO = True  # Show live video window (disable for headless operation)

# ========================================================================
# END OF CONFIGURATION
# ========================================================================

print("CONFIGURATION:")
print(f"  Video Source: {VIDEO_SOURCE}")
print(f"  Telemetry: {COM_PORT}")
print(f"  Database: {DB_NAME}")
print(f"  Confidence: {CONFIDENCE_THRESHOLD}")
print(f"  Tracking: {'ON' if USE_OBJECT_TRACKING else 'OFF'}")
print(f"  Alerts: {'ON' if USE_EMAIL_ALERTS else 'OFF'}")
print(f"  Zones: {'ON' if USE_DETECTION_ZONES else 'OFF'}")
print(f"  Heatmap: {'ON' if USE_HEATMAP else 'OFF'}")
if ALLOWED_CLASSES:
    print(f"  Detecting: {', '.join(ALLOWED_CLASSES)}")
else:
    print(f"  Detecting: All objects (80 classes)")
print()

# Confirmation
proceed = input("Start detection? (y/n): ").lower()
if proceed != 'y':
    print("Cancelled by user")
    sys.exit(0)

try:
    # Initialize system
    print("\nInitializing system...")
    system = PixhawkObjectDetection(
        video_source=VIDEO_SOURCE,
        mavlink_connection=COM_PORT,
        db_path=DB_NAME
    )
    
    print("✓ System initialized\n")
    
    # Start detection
    system.start_detection(
        display=DISPLAY_VIDEO,
        save_video=SAVE_VIDEO,
        use_tracking=USE_OBJECT_TRACKING,
        use_alerts=USE_EMAIL_ALERTS,
        use_zones=USE_DETECTION_ZONES,
        use_heatmap=USE_HEATMAP,
        allowed_classes=ALLOWED_CLASSES
    )
    
    print("\n✓ Flight complete!")
    print(f"\nFiles created:")
    print(f"  • Database: {DB_NAME}")
    if SAVE_VIDEO:
        print(f"  • Video: flight_output.mp4")
    if USE_HEATMAP:
        print(f"  • Heatmap: flight_heatmap.jpg")
    
    print("\nNext steps:")
    print("  1. View results: python utils/view_results.py")
    print("  2. Export to Google Earth: python utils/export_kml.py")
    print("  3. Generate reports: python utils/analysis_report.py")

except KeyboardInterrupt:
    print("\n\n⚠ Stopped by user (Ctrl+C)")
    print("Flight data saved up to interruption point")
    
except Exception as e:
    print(f"\n✗ ERROR: {e}")
    print("\nTroubleshooting:")
    print("  1. Check camera index is correct")
    print("     Run: python utils/find_camera.py")
    print("  2. Check COM port is correct")
    print("     Open Device Manager → Ports (COM & LPT)")
    print("  3. Make sure Mission Planner is CLOSED")
    print("  4. Verify drone is powered on")
    print("  5. Check VRX is showing video")
    print("  6. Check Holybro radio is connected")
    
    import traceback
    print("\nDetailed error:")
    traceback.print_exc()
    
    sys.exit(1)