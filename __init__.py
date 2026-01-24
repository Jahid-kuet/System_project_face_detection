"""
DroneDetection Package
Complete object detection system for drone video feeds
"""

__version__ = "1.0.0"
__author__ = "DroneDetection"

# Convenience imports
from core.detector import DroneObjectDetector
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
