"""
fly_and_detect.py
Live camera face detection & recognition system

Modes:
  1. Detect  - Find all faces in camera feed
  2. Enroll  - Save your face with a name for future recognition
  3. Recognize - Detect + identify enrolled people

BEFORE RUNNING:
1. Camera connected (built-in or USB webcam)
2. Run: python utils/find_camera.py to find your camera index
"""

import cv2
from core.face_detector import FaceDetector
from datetime import datetime
import sys
import os

print("\n" + "="*70)
print("FACE DETECTION & RECOGNITION SYSTEM")
print("="*70)

# ========================================================================
# CONFIGURATION
# ========================================================================

CAMERA_INDEX = 0          # Camera index (run utils/find_camera.py to find)
CONFIDENCE_THRESHOLD = 0.5
SAVE_VIDEO = True
DETECTION_VIDEO = "face_detection_output.mp4"
RECOGNITION_VIDEO = "face_recognition_output.mp4"
DB_NAME = "face_detections.db"  # Single database, reused across sessions

# ========================================================================

print("\nModes:")
print("  1. Face Detection     - Detect all faces (no recognition)")
print("  2. Enroll Faces       - Register faces with names")
print("  3. Face Recognition   - Detect + identify known people")
print("  4. Manage Enrolled    - View/remove enrolled people")

mode = input("\nSelect mode (1-4): ").strip()

# ====================================================================
# MODE 1: FACE DETECTION ONLY
# ====================================================================
if mode == '1':
    print(f"\n  Camera: {CAMERA_INDEX}")
    print(f"  Database: {DB_NAME}")
    print(f"  Confidence: {CONFIDENCE_THRESHOLD}")
    print()

    proceed = input("Start face detection? (y/n): ").lower()
    if proceed != 'y':
        sys.exit(0)

    detector = FaceDetector(db_path=DB_NAME)
    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        print(f"\nERROR: Cannot open camera {CAMERA_INDEX}")
        print("Run: python utils/find_camera.py")
        sys.exit(1)

    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30

    out = None
    if SAVE_VIDEO:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(DETECTION_VIDEO, fourcc, fps,
                              (frame_width, frame_height))

    frame_num = 0
    total_detections = 0
    start_time = datetime.now()

    print(f"\n{'='*70}")
    print("FACE DETECTION STARTED  |  Press Q to quit, S for screenshot")
    print(f"{'='*70}\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        processed_frame, detections = detector.process_frame(
            frame, frame_num, CONFIDENCE_THRESHOLD
        )
        total_detections += len(detections)

        info = f"Faces: {len(detections)} | Frame: {frame_num} | Total: {total_detections}"
        cv2.putText(processed_frame, info, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        if out:
            out.write(processed_frame)

        cv2.imshow('Face Detection - Press Q to Quit', processed_frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            cv2.imwrite(f"screenshot_{frame_num}.jpg", processed_frame)
            print(f"  Screenshot saved: screenshot_{frame_num}.jpg")

        frame_num += 1
        if frame_num % 100 == 0:
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"  Frame {frame_num} | Faces: {total_detections} | FPS: {frame_num/elapsed:.1f}")

    cap.release()
    if out:
        out.release()
    cv2.destroyAllWindows()

    detector.save_session(start_time, datetime.now(), frame_num,
                          total_detections, f"Camera {CAMERA_INDEX}")

    duration = (datetime.now() - start_time).total_seconds()
    print(f"\n{'='*70}")
    print("SESSION SUMMARY")
    print(f"{'='*70}")
    print(f"  Duration: {duration:.1f}s | Frames: {frame_num} | Faces: {total_detections}")
    if SAVE_VIDEO:
        print(f"  Video saved: {DETECTION_VIDEO}")
    print(f"  Database: {DB_NAME}")
    print(f"{'='*70}\n")

# ====================================================================
# MODE 2: ENROLL FACES
# ====================================================================
elif mode == '2':
    try:
        from core.face_recognizer import FaceRecognizer
    except ImportError as e:
        print(f"\nERROR: {e}")
        sys.exit(1)

    print("\n  Initializing face recognizer...")
    recognizer = FaceRecognizer()
    recognizer.list_enrolled()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"\nERROR: Cannot open camera {CAMERA_INDEX}")
        sys.exit(1)

    print(f"\n{'='*70}")
    print("FACE ENROLLMENT MODE")
    print(f"{'='*70}")
    print("  Look at the camera and press SPACE to capture")
    print("  Press Q to quit enrollment")
    print(f"{'='*70}\n")

    name = input("  Enter your name: ").strip()
    if not name:
        print("  No name entered. Exiting.")
        cap.release()
        sys.exit(0)

    samples_taken = 0
    target_samples = 15

    print(f"\n  Taking {target_samples} samples for '{name}'")
    print("  Tips for better accuracy:")
    print("    - Look straight, then slightly left/right/up/down")
    print("    - Move closer and farther from camera")
    print("    - Vary your expression slightly\n")

    while samples_taken < target_samples:
        ret, frame = cap.read()
        if not ret:
            break

        display = frame.copy()
        cv2.putText(display, f"Enrolling: {name}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(display, f"Samples: {samples_taken}/{target_samples} - Press SPACE to capture",
                    (10, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(display, "Press Q to finish early",
                    (10, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        cv2.imshow('Face Enrollment - SPACE to capture, Q to quit', display)
        key = cv2.waitKey(1) & 0xFF

        if key == ord(' '):
            success = recognizer.enroll_face(frame, name)
            if success:
                samples_taken += 1
                # Flash green briefly
                flash = frame.copy()
                cv2.rectangle(flash, (0, 0), (flash.shape[1], flash.shape[0]),
                             (0, 255, 0), 15)
                cv2.putText(flash, f"Captured! ({samples_taken}/{target_samples})",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.imshow('Face Enrollment - SPACE to capture, Q to quit', flash)
                cv2.waitKey(500)
        elif key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    if samples_taken > 0:
        print(f"\n  Enrollment complete! {samples_taken} sample(s) saved for '{name}'")
        print(f"  Face images saved in: known_faces/{name}/")
        print(f"  Data saved in: face_data.json")
    else:
        print("\n  No samples captured.")

    recognizer.list_enrolled()

# ====================================================================
# MODE 3: FACE RECOGNITION
# ====================================================================
elif mode == '3':
    try:
        from core.face_recognizer import FaceRecognizer
    except ImportError as e:
        print(f"\nERROR: {e}")
        sys.exit(1)

    print("\n  Initializing face recognizer...")
    recognizer = FaceRecognizer()

    if not recognizer.known_faces:
        print("\n  No faces enrolled yet!")
        print("  Run this script and select Mode 2 to enroll faces first.")
        sys.exit(0)

    recognizer.list_enrolled()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"\nERROR: Cannot open camera {CAMERA_INDEX}")
        sys.exit(1)

    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30

    out = None
    if SAVE_VIDEO:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(RECOGNITION_VIDEO, fourcc, fps,
                              (frame_width, frame_height))

    frame_num = 0
    start_time = datetime.now()
    recognition_counts = {}

    print(f"\n{'='*70}")
    print("FACE RECOGNITION STARTED  |  Press Q to quit, S for screenshot")
    print(f"{'='*70}\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # LBPH is fast enough to run every frame
        results = recognizer.recognize_faces(frame)

        # Update counts
        for r in results:
            n = r['name']
            recognition_counts[n] = recognition_counts.get(n, 0) + 1

        # Draw results
        display = recognizer.draw_results(frame.copy(), results)

        # Info overlay
        known_count = sum(1 for r in results if r['name'] != "Unknown")
        unknown_count = sum(1 for r in results if r['name'] == "Unknown")
        info = f"Known: {known_count} | Unknown: {unknown_count} | Frame: {frame_num}"
        cv2.putText(display, info, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        if out:
            out.write(display)

        cv2.imshow('Face Recognition - Press Q to Quit', display)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            cv2.imwrite(f"recognition_{frame_num}.jpg", display)
            print(f"  Screenshot saved: recognition_{frame_num}.jpg")

        frame_num += 1
        if frame_num % 90 == 0:
            elapsed = (datetime.now() - start_time).total_seconds()
            names_seen = [n for n in recognition_counts if n != "Unknown"]
            print(f"  Frame {frame_num} | FPS: {frame_num/elapsed:.1f} | Recognized: {', '.join(names_seen) if names_seen else 'none'}")

    cap.release()
    if out:
        out.release()
    cv2.destroyAllWindows()

    duration = (datetime.now() - start_time).total_seconds()
    print(f"\n{'='*70}")
    print("RECOGNITION SUMMARY")
    print(f"{'='*70}")
    print(f"  Duration: {duration:.1f}s | Frames: {frame_num}")
    if recognition_counts:
        print(f"\n  People seen:")
        for name, count in sorted(recognition_counts.items(),
                                  key=lambda x: x[1], reverse=True):
            label = name if name != "Unknown" else "Unknown faces"
            print(f"    - {label}: {count} detection(s)")
    if SAVE_VIDEO:
        print(f"\n  Video saved: {RECOGNITION_VIDEO}")
    print(f"{'='*70}\n")

# ====================================================================
# MODE 4: MANAGE ENROLLED FACES
# ====================================================================
elif mode == '4':
    try:
        from core.face_recognizer import FaceRecognizer
    except ImportError as e:
        print(f"\nERROR: {e}")
        sys.exit(1)

    recognizer = FaceRecognizer()
    recognizer.list_enrolled()

    if not recognizer.known_faces:
        sys.exit(0)

    print("\n  Options:")
    print("    1. Remove a person")
    print("    2. Remove ALL enrolled faces")

    choice = input("\n  Select (1-2) or Enter to cancel: ").strip()

    if choice == '1':
        name = input("  Enter name to remove: ").strip()
        recognizer.remove_person(name)
        recognizer.list_enrolled()
    elif choice == '2':
        confirm = input("  Are you sure? This removes ALL data (yes/no): ").lower()
        if confirm == 'yes':
            for name in list(recognizer.known_faces.keys()):
                recognizer.remove_person(name)
            print("  All enrolled faces removed.")

else:
    print("\nInvalid option. Please select 1-4.")