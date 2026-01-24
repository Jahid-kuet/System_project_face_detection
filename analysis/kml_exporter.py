"""
kml_exporter.py
Export detection data to Google Earth KML format

This module provides functions to export flight detection data
to KML files that can be viewed in Google Earth.
"""

import os
import sqlite3
from datetime import datetime


def export_flight_data(db_path, output_dir):
    """
    Export all detection data from a flight database to KML files
    
    Args:
        db_path: Path to the SQLite database file
        output_dir: Directory to save KML files
    
    Returns:
        dict: Paths to generated KML files
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all detections with GPS data
    cursor.execute("""
        SELECT id, timestamp, object_class, confidence, 
               latitude, longitude, altitude, heading, ground_speed
        FROM detections 
        WHERE latitude != 0 AND longitude != 0
        ORDER BY timestamp
    """)
    
    detections = cursor.fetchall()
    conn.close()
    
    if not detections:
        print("✗ No GPS data found in database")
        return None
    
    # Generate main detections KML
    kml_all = generate_detections_kml(detections, "All Detections")
    all_path = os.path.join(output_dir, "all_detections.kml")
    with open(all_path, 'w') as f:
        f.write(kml_all)
    
    # Generate flight path KML
    kml_path = generate_flight_path_kml(detections)
    path_file = os.path.join(output_dir, "flight_path.kml")
    with open(path_file, 'w') as f:
        f.write(kml_path)
    
    # Generate KML by class
    classes = set(d[2] for d in detections)
    class_files = {}
    
    for obj_class in classes:
        class_detections = [d for d in detections if d[2] == obj_class]
        kml_class = generate_detections_kml(class_detections, f"{obj_class.title()} Detections")
        class_file = os.path.join(output_dir, f"{obj_class}_detections.kml")
        with open(class_file, 'w') as f:
            f.write(kml_class)
        class_files[obj_class] = class_file
    
    print(f"✓ Generated {len(detections)} detection markers")
    print(f"✓ Generated flight path")
    print(f"✓ Generated {len(classes)} class-specific files")
    
    return {
        'all_detections': all_path,
        'flight_path': path_file,
        'by_class': class_files
    }


def generate_detections_kml(detections, name):
    """
    Generate KML content for a list of detections
    
    Args:
        detections: List of detection tuples
        name: Name for the KML document
    
    Returns:
        str: KML content
    """
    kml = f'''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document>
    <name>{name}</name>
    <description>Object detections from drone flight</description>
    
    <Style id="personMarker">
        <IconStyle>
            <color>ff0000ff</color>
            <scale>1.0</scale>
            <Icon><href>http://maps.google.com/mapfiles/kml/shapes/man.png</href></Icon>
        </IconStyle>
    </Style>
    
    <Style id="carMarker">
        <IconStyle>
            <color>ff00ff00</color>
            <scale>1.0</scale>
            <Icon><href>http://maps.google.com/mapfiles/kml/shapes/cabs.png</href></Icon>
        </IconStyle>
    </Style>
    
    <Style id="defaultMarker">
        <IconStyle>
            <color>ffff0000</color>
            <scale>0.8</scale>
            <Icon><href>http://maps.google.com/mapfiles/kml/shapes/target.png</href></Icon>
        </IconStyle>
    </Style>
'''
    
    for det in detections:
        det_id, timestamp, obj_class, confidence, lat, lon, alt, heading, speed = det
        
        # Choose style based on class
        if obj_class == 'person':
            style = 'personMarker'
        elif obj_class in ['car', 'truck', 'bus']:
            style = 'carMarker'
        else:
            style = 'defaultMarker'
        
        kml += f'''
    <Placemark>
        <name>{obj_class.title()}</name>
        <description><![CDATA[
            <b>Object:</b> {obj_class}<br/>
            <b>Confidence:</b> {confidence:.1%}<br/>
            <b>Altitude:</b> {alt:.1f}m<br/>
            <b>Speed:</b> {speed:.1f} m/s<br/>
            <b>Heading:</b> {heading:.0f}°<br/>
            <b>Time:</b> {timestamp}
        ]]></description>
        <styleUrl>#{style}</styleUrl>
        <Point>
            <altitudeMode>absolute</altitudeMode>
            <coordinates>{lon},{lat},{alt}</coordinates>
        </Point>
    </Placemark>
'''
    
    kml += '''
</Document>
</kml>
'''
    return kml


def generate_flight_path_kml(detections):
    """
    Generate KML content for the flight path
    
    Args:
        detections: List of detection tuples
    
    Returns:
        str: KML content
    """
    kml = '''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document>
    <name>Flight Path</name>
    <description>Drone flight path</description>
    
    <Style id="flightPath">
        <LineStyle>
            <color>ff00ff00</color>
            <width>3</width>
        </LineStyle>
    </Style>
    
    <Placemark>
        <name>Flight Path</name>
        <styleUrl>#flightPath</styleUrl>
        <LineString>
            <altitudeMode>absolute</altitudeMode>
            <coordinates>
'''
    
    for det in detections:
        lat, lon, alt = det[4], det[5], det[6]
        kml += f"                {lon},{lat},{alt}\n"
    
    kml += '''            </coordinates>
        </LineString>
    </Placemark>
    
    <Placemark>
        <name>Start Point</name>
        <Style>
            <IconStyle>
                <color>ff00ff00</color>
                <Icon><href>http://maps.google.com/mapfiles/kml/paddle/go.png</href></Icon>
            </IconStyle>
        </Style>
        <Point>
            <coordinates>'''
    
    # Start point
    start = detections[0]
    kml += f"{start[5]},{start[4]},{start[6]}"
    
    kml += '''</coordinates>
        </Point>
    </Placemark>
    
    <Placemark>
        <name>End Point</name>
        <Style>
            <IconStyle>
                <color>ff0000ff</color>
                <Icon><href>http://maps.google.com/mapfiles/kml/paddle/stop.png</href></Icon>
            </IconStyle>
        </Style>
        <Point>
            <coordinates>'''
    
    # End point
    end = detections[-1]
    kml += f"{end[5]},{end[4]},{end[6]}"
    
    kml += '''</coordinates>
        </Point>
    </Placemark>
    
</Document>
</kml>
'''
    return kml


def export_single_detection(detection, output_file):
    """
    Export a single detection to KML
    
    Args:
        detection: Detection dictionary with lat, lon, alt, class, confidence
        output_file: Path to save KML file
    """
    kml = f'''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document>
    <name>Detection: {detection['class']}</name>
    <Placemark>
        <name>{detection['class'].title()}</name>
        <description>Confidence: {detection['confidence']:.1%}</description>
        <Point>
            <coordinates>{detection['longitude']},{detection['latitude']},{detection.get('altitude', 0)}</coordinates>
        </Point>
    </Placemark>
</Document>
</kml>
'''
    with open(output_file, 'w') as f:
        f.write(kml)
    print(f"✓ Exported to {output_file}")


if __name__ == "__main__":
    print("KML Exporter Module")
    print("\nUsage:")
    print("  from analysis.kml_exporter import export_flight_data")
    print("  export_flight_data('flight_data.db', 'output_kml/')")
