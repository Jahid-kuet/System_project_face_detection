"""
view_results.py - View and analyze flight detection results
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analysis.database_viewer import DetectionAnalyzer
import glob

print("\n" + "="*70)
print("FLIGHT RESULTS VIEWER")
print("="*70 + "\n")

# Find most recent database
db_files = glob.glob("flight_*.db")
if not db_files:
    print("✗ No flight databases found")
    print("Run a flight first: python fly_and_detect.py")
    exit()

# Sort by modification time
db_files.sort(key=os.path.getmtime, reverse=True)

print("Available databases:")
from datetime import datetime
for i, db in enumerate(db_files[:5], 1):
    size = os.path.getsize(db) / 1024
    mtime = os.path.getmtime(db)
    date = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')
    print(f"  {i}. {db} ({size:.1f} KB) - {date}")

choice = input("\nSelect database (1-5) or press Enter for most recent: ").strip()
if choice:
    db_file = db_files[int(choice)-1]
else:
    db_file = db_files[0]

print(f"\nLoading: {db_file}")
analyzer = DetectionAnalyzer(db_file)

# Generate comprehensive report
analyzer.generate_report()

# Ask what to do next
print("\nOptions:")
print("  1. Generate plots")
print("  2. Export to CSV")
print("  3. Export to Excel")
print("  4. Export to JSON")
print("  5. Search detections")
print("  6. All of the above")

choice = input("\nSelect option (1-6): ").strip()

if choice == '1' or choice == '6':
    print("\nGenerating plots...")
    analyzer.plot_comprehensive_analysis()

if choice == '2' or choice == '6':
    print("\nExporting to CSV...")
    analyzer.export_to_csv(db_file.replace('.db', '.csv'))

if choice == '3' or choice == '6':
    print("\nExporting to Excel...")
    analyzer.export_to_excel(db_file.replace('.db', '.xlsx'))

if choice == '4' or choice == '6':
    print("\nExporting to JSON...")
    analyzer.export_to_json(db_file.replace('.db', '.json'))

if choice == '5' or choice == '6':
    print("\nSearch Options:")
    print("  1. All cars")
    print("  2. All people")
    print("  3. High confidence detections (>80%)")
    print("  4. Custom search")
    
    search = input("Select (1-4): ").strip()
    
    if search == '1':
        results = analyzer.search_detections(class_name='car')
        print(f"\nFound {len(results)} cars")
        if len(results) > 0:
            print(results[['timestamp', 'confidence', 'latitude', 'longitude']].head(10))
    
    elif search == '2':
        results = analyzer.search_detections(class_name='person')
        print(f"\nFound {len(results)} people")
        if len(results) > 0:
            print(results[['timestamp', 'confidence', 'latitude', 'longitude']].head(10))
    
    elif search == '3':
        results = analyzer.search_detections(min_confidence=0.8)
        print(f"\nFound {len(results)} high-confidence detections")
        if len(results) > 0:
            print(results[['object_class', 'confidence', 'latitude', 'longitude']].head(10))
    
    elif search == '4':
        obj_class = input("Object class (or Enter for all): ").strip()
        min_conf = input("Minimum confidence (0-1, default 0.5): ").strip()
        
        results = analyzer.search_detections(
            class_name=obj_class if obj_class else None,
            min_confidence=float(min_conf) if min_conf else 0.5
        )
        print(f"\nFound {len(results)} detections")
        if len(results) > 0:
            print(results.head(10))

print("\n✓ Analysis complete!")
