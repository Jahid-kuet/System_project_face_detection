"""
heatmap.py
Detection heatmap generation and visualization
"""

import cv2
import numpy as np


class HeatmapGenerator:
    """Generate detection heatmaps"""
    
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.heatmap = np.zeros((height, width), dtype=np.float32)
        self.detection_count = 0
    
    def add_detection(self, center_x, center_y, weight=1.0):
        """Add detection to heatmap"""
        x, y = int(center_x), int(center_y)
        if 0 <= x < self.width and 0 <= y < self.height:
            # Create gaussian around detection point
            sigma = 30
            y_grid, x_grid = np.ogrid[-y:self.height-y, -x:self.width-x]
            gaussian = np.exp(-(x_grid*x_grid + y_grid*y_grid) / (2*sigma*sigma))
            self.heatmap += gaussian * weight
            self.detection_count += 1
    
    def get_heatmap_overlay(self, frame):
        """Get heatmap overlay on frame"""
        if self.detection_count == 0:
            return frame
        
        # Normalize heatmap
        normalized = cv2.normalize(self.heatmap, None, 0, 255, cv2.NORM_MINMAX)
        normalized = normalized.astype(np.uint8)
        
        # Apply colormap
        heatmap_colored = cv2.applyColorMap(normalized, cv2.COLORMAP_JET)
        
        # Blend with frame
        overlay = cv2.addWeighted(frame, 0.6, heatmap_colored, 0.4, 0)
        
        return overlay
    
    def save_heatmap(self, filename="detection_heatmap.jpg"):
        """Save heatmap image"""
        if self.detection_count == 0:
            print("No detections to create heatmap")
            return
        
        normalized = cv2.normalize(self.heatmap, None, 0, 255, cv2.NORM_MINMAX)
        normalized = normalized.astype(np.uint8)
        heatmap_colored = cv2.applyColorMap(normalized, cv2.COLORMAP_JET)
        
        cv2.imwrite(filename, heatmap_colored)
        print(f"✓ Heatmap saved: {filename}")
    
    def reset(self):
        """Reset heatmap data"""
        self.heatmap = np.zeros((self.height, self.width), dtype=np.float32)
        self.detection_count = 0


if __name__ == "__main__":
    print("Heatmap Generator Module")
    print("Use: heatmap = HeatmapGenerator(width, height)")
