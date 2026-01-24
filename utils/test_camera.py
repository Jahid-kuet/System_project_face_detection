"""
test_camera.py - Test camera video feed
Use this to verify your camera is working before running detection
"""

import cv2

CAMERA_INDEX = 1  # ← Change to your camera number (run find_camera.py to discover)

print(f"Opening camera {CAMERA_INDEX}...")
print("Press 'q' to quit\n")

cap = cv2.VideoCapture(CAMERA_INDEX)

if not cap.isOpened():
    print(f"✗ Cannot open camera {CAMERA_INDEX}")
    print("Run: python utils/find_camera.py")
    exit()

print("✓ Camera opened")
print("You should see video window")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Cannot read frame")
        break
    
    # Add info text
    cv2.putText(frame, f"Camera {CAMERA_INDEX} Test", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    
    cv2.imshow('Camera Test', frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("\n✓ Test complete")
