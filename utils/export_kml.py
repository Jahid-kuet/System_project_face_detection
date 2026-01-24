"""
export_kml.py - Export detection data to Google Earth KML format
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analysis.database_viewer import DetectionAnalyzer
import glob

print("\n" + "="*70)
print("GOOGLE EARTH KML EXPORTER")
print("="*70 + "\n")

# Find databases
db_files = glob.glob("flight_*.db")
if not db_files:
    print("✗ No flight databases found")
    exit()

db_files.sort(key=os.path.getmtime, reverse=True)

print("Available databases:")
for i, db in enumerate(db_files[:5], 1):
    print(f"  {i}. {db}")

choice = input("\nSelect database (1-5) or Enter for most recent: ").strip()
if choice:
    db_file = db_files[int(choice)-1]
else:
    db_file = db_files[0]

print(f"\nExporting: {db_file}")

# Create output directory
output_dir = db_file.replace('.db', '_kml')
os.makedirs(output_dir, exist_ok=True)

# Load detections
analyzer = DetectionAnalyzer(db_file)
df = analyzer.get_all_detections()

# Filter detections with GPS data
df_gps = df[(df['latitude'] != 0) & (df['longitude'] != 0)]

if df_gps.empty:
    print("✗ No GPS data found in database")
    print("This flight may not have had GPS lock")
    exit()

# Generate KML content
kml_content = '''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document>
    <name>Drone Detection Results</name>
    <description>Object detections from drone flight</description>
    
    <Style id="detectMarker">
        <IconStyle>
            <color>ff0000ff</color>
            <scale>1.0</scale>
            <Icon>
                <href>http://maps.google.com/mapfiles/kml/shapes/target.png</href>
            </Icon>
        </IconStyle>
    </Style>
    
'''

# Add placemarks for each detection
for idx, row in df_gps.iterrows():
    kml_content += f'''
    <Placemark>
        <name>{row['object_class']}</name>
        <description>
            Class: {row['object_class']}
            Confidence: {row['confidence']:.1%}
            Altitude: {row['altitude']:.1f}m
            Time: {row['timestamp']}
        </description>
        <styleUrl>#detectMarker</styleUrl>
        <Point>
            <coordinates>{row['longitude']},{row['latitude']},{row['altitude']}</coordinates>
        </Point>
    </Placemark>
'''

# Add flight path
if len(df_gps) > 1:
    kml_content += '''
    <Placemark>
        <name>Flight Path</name>
        <Style>
            <LineStyle>
                <color>ff00ff00</color>
                <width>2</width>
            </LineStyle>
        </Style>
        <LineString>
            <altitudeMode>absolute</altitudeMode>
            <coordinates>
'''
    for idx, row in df_gps.iterrows():
        kml_content += f"                {row['longitude']},{row['latitude']},{row['altitude']}\n"
    
    kml_content += '''            </coordinates>
        </LineString>
    </Placemark>
'''

kml_content += '''
</Document>
</kml>
'''

# Save KML file
kml_file = os.path.join(output_dir, 'all_detections.kml')
with open(kml_file, 'w') as f:
    f.write(kml_content)

print(f"\n✓ KML file saved: {kml_file}")
print(f"Total detections with GPS: {len(df_gps)}")

print("\nTo view in Google Earth:")
print(f"  1. Open Google Earth Pro")
print(f"  2. File → Open")
print(f"  3. Navigate to {output_dir}")
print(f"  4. Open all_detections.kml")
