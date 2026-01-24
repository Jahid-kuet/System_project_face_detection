"""
find_camera.py - Find your USB capture card index
Run this script to discover available cameras on your system
"""

import cv2

print("\n" + "="*60)
print("CAMERA FINDER")
print("="*60 + "\n")
print("Searching for cameras (this may take 10-15 seconds)...\n")

cameras_found = []

for i in range(10):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            print(f"✓ Camera {i}: {width}x{height} @ {fps}fps")
            cameras_found.append(i)
        cap.release()

print("\n" + "="*60)
if cameras_found:
    print(f"Found {len(cameras_found)} camera(s): {cameras_found}")
    print("\nTo test a camera:")
    print("  python utils/test_camera.py")
else:
    print("✗ No cameras found")
    print("\nTroubleshooting:")
    print("  1. Plug in USB capture card")
    print("  2. Turn on VRX receiver")
    print("  3. Check USB connection")
print("="*60 + "\n")
