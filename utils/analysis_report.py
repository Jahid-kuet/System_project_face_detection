"""
analysis_report.py - Generate PDF analysis report from flight data
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analysis.database_viewer import DetectionAnalyzer
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import glob

print("\n" + "="*70)
print("FLIGHT ANALYSIS REPORT GENERATOR")
print("="*70 + "\n")

# Find database
db_files = glob.glob("flight_*.db")
if not db_files:
    print("✗ No flight databases found")
    exit()

db_files.sort(key=os.path.getmtime, reverse=True)
db_file = db_files[0]

print(f"Analyzing: {db_file}\n")

analyzer = DetectionAnalyzer(db_file)
df = analyzer.get_all_detections()

if df.empty:
    print("✗ No detections found in database")
    exit()

# Create PDF report
pdf_file = db_file.replace('.db', '_report.pdf')

with PdfPages(pdf_file) as pdf:
    # Page 1: Summary
    fig = plt.figure(figsize=(11, 8.5))
    fig.text(0.5, 0.95, 'DRONE FLIGHT DETECTION REPORT', 
             ha='center', fontsize=20, weight='bold')
    
    stats = analyzer.get_detection_stats()
    
    summary_text = f'''
    Flight Database: {db_file}
    Total Detections: {len(df)}
    
    Top 5 Detected Objects:
    '''
    
    top5 = stats['class_counts'].head(5)
    for _, row in top5.iterrows():
        summary_text += f"    {row['object_class']}: {int(row['count'])} ({row['avg_confidence']:.1%} avg confidence)\n"
    
    if df['latitude'].sum() != 0:
        df_gps = df[df['latitude'] != 0]
        if len(df_gps) > 0:
            summary_text += f'''
    
    Flight Statistics:
        Detections with GPS: {len(df_gps)}
        Average Altitude: {df_gps['altitude'].mean():.1f}m
        Max Altitude: {df_gps['altitude'].max():.1f}m
        Average Speed: {df_gps['ground_speed'].mean():.1f} m/s
        
    GPS Coverage:
        North: {df_gps['latitude'].max():.6f}
        South: {df_gps['latitude'].min():.6f}
        East: {df_gps['longitude'].max():.6f}
        West: {df_gps['longitude'].min():.6f}
    '''
    
    fig.text(0.1, 0.7, summary_text, fontsize=11, family='monospace',
             verticalalignment='top')
    
    pdf.savefig(fig)
    plt.close()
    
    # Page 2: Comprehensive plots
    analyzer.plot_comprehensive_analysis()
    pdf.savefig()
    plt.close()

print(f"\n✓ Report saved: {pdf_file}")
print(f"Open with any PDF viewer")
