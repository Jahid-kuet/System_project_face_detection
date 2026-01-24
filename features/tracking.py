"""
tracking.py
Object tracking across video frames using centroid tracking
"""

import cv2
import numpy as np
from collections import defaultdict, deque
import time


class ObjectTracker:
    """Track objects across frames using centroid tracking"""
    
    def __init__(self, max_disappeared=50):
        self.next_object_id = 0
        self.objects = {}
        self.disappeared = {}
        self.max_disappeared = max_disappeared
        self.object_history = defaultdict(list)
    
    def register(self, centroid, class_name):
        """Register new object"""
        self.objects[self.next_object_id] = {
            'centroid': centroid,
            'class': class_name,
            'history': deque(maxlen=30),
            'first_seen': time.time()
        }
        self.objects[self.next_object_id]['history'].append(centroid)
        self.disappeared[self.next_object_id] = 0
        self.next_object_id += 1
        return self.next_object_id - 1
    
    def deregister(self, object_id):
        """Remove object from tracking"""
        del self.objects[object_id]
        del self.disappeared[object_id]
    
    def update(self, detections):
        """Update tracked objects with new detections"""
        if len(detections) == 0:
            for object_id in list(self.disappeared.keys()):
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)
            return self.objects
        
        input_centroids = np.array([d['center'] for d in detections])
        input_classes = [d['class'] for d in detections]
        
        if len(self.objects) == 0:
            for i, detection in enumerate(detections):
                self.register(input_centroids[i], input_classes[i])
        else:
            object_ids = list(self.objects.keys())
            object_centroids = np.array([self.objects[oid]['centroid'] for oid in object_ids])
            
            D = np.linalg.norm(object_centroids[:, np.newaxis] - input_centroids, axis=2)
            
            rows = D.min(axis=1).argsort()
            cols = D.argmin(axis=1)[rows]
            
            used_rows = set()
            used_cols = set()
            
            for row, col in zip(rows, cols):
                if row in used_rows or col in used_cols:
                    continue
                
                if D[row, col] < 50:
                    object_id = object_ids[row]
                    self.objects[object_id]['centroid'] = input_centroids[col]
                    self.objects[object_id]['history'].append(input_centroids[col])
                    self.disappeared[object_id] = 0
                    
                    used_rows.add(row)
                    used_cols.add(col)
            
            unused_rows = set(range(D.shape[0])) - used_rows
            unused_cols = set(range(D.shape[1])) - used_cols
            
            for row in unused_rows:
                object_id = object_ids[row]
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)
            
            for col in unused_cols:
                self.register(input_centroids[col], input_classes[col])
        
        return self.objects
    
    def draw_tracks(self, frame):
        """Draw tracking lines on frame"""
        for object_id, obj_data in self.objects.items():
            history = list(obj_data['history'])
            if len(history) > 1:
                points = np.array(history, dtype=np.int32)
                cv2.polylines(frame, [points], False, (0, 255, 255), 2)
                
                cx, cy = obj_data['centroid']
                cv2.circle(frame, (int(cx), int(cy)), 5, (0, 0, 255), -1)
                cv2.putText(frame, f"ID:{object_id}", (int(cx)+10, int(cy)),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
        return frame


if __name__ == "__main__":
    print("Object Tracking Module")
    print("Use: tracker = ObjectTracker()")
