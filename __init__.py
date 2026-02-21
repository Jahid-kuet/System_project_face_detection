"""
"""FaceDetection Package
Live camera face detection and recognition system
"""

__version__ = "2.0.0"
__author__ = "FaceDetection"

# Convenience imports
from core.face_detector import FaceDetector
from integration.pixhawk import PixhawkObjectDetection
from analysis.database_viewer import DetectionAnalyzer
from features.tracking import ObjectTracker
from features.alerts import AlertSystem
from features.zones import DetectionZone
from features.heatmap import HeatmapGenerator

__all__ = [
    'DroneObjectDetector',
    'PixhawkObjectDetection', 
    'DetectionAnalyzer',
    'ObjectTracker',
    'AlertSystem',
    'DetectionZone',
    'HeatmapGenerator'
]
