"""
zones.py
Detection zone management for limiting detection areas
"""

import cv2


class DetectionZone:
    """Define and manage detection zones"""
    
    def __init__(self):
        self.zones = []
        self.current_zone = None
    
    def add_zone(self, name, x1, y1, x2, y2, frame_width, frame_height):
        """Add detection zone"""
        # Convert to absolute coordinates
        zone = {
            'name': name,
            'x1': int(x1 * frame_width) if x1 <= 1 else int(x1),
            'y1': int(y1 * frame_height) if y1 <= 1 else int(y1),
            'x2': int(x2 * frame_width) if x2 <= 1 else int(x2),
            'y2': int(y2 * frame_height) if y2 <= 1 else int(y2),
        }
        self.zones.append(zone)
        return zone
    
    def draw_zones(self, frame):
        """Draw all zones on frame"""
        for zone in self.zones:
            cv2.rectangle(frame, (zone['x1'], zone['y1']), 
                         (zone['x2'], zone['y2']), (255, 0, 0), 2)
            cv2.putText(frame, zone['name'], (zone['x1']+5, zone['y1']+20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        return frame
    
    def is_in_zone(self, center_x, center_y):
        """Check if point is in any zone"""
        for zone in self.zones:
            if (zone['x1'] <= center_x <= zone['x2'] and 
                zone['y1'] <= center_y <= zone['y2']):
                return True, zone['name']
        return False, None
    
    def clear_zones(self):
        """Remove all zones"""
        self.zones = []
    
    def remove_zone(self, name):
        """Remove zone by name"""
        self.zones = [z for z in self.zones if z['name'] != name]


if __name__ == "__main__":
    print("Detection Zone Module")
    print("Use: zone = DetectionZone()")
