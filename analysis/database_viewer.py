"""
database_viewer.py
Complete database analytics and visualization
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
import numpy as np


class DetectionAnalyzer:
    def __init__(self, db_path="drone_detections.db"):
        self.db_path = db_path
    
    def get_all_detections(self):
        """Retrieve all detections as DataFrame"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("SELECT * FROM detections", conn)
        conn.close()
        return df
    
    def get_detections_by_class(self, class_name):
        """Get detections for specific object class"""
        conn = sqlite3.connect(self.db_path)
        query = "SELECT * FROM detections WHERE object_class = ?"
        df = pd.read_sql_query(query, conn, params=(class_name,))
        conn.close()
        return df
    
    def get_session_summary(self):
        """Get summary of all sessions"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("SELECT * FROM sessions", conn)
        conn.close()
        return df
    
    def get_detection_stats(self):
        """Get statistics about detections"""
        conn = sqlite3.connect(self.db_path)
        
        # Count by class
        class_counts = pd.read_sql_query("""
            SELECT object_class, COUNT(*) as count, 
                   AVG(confidence) as avg_confidence,
                   AVG(area) as avg_area,
                   MIN(confidence) as min_confidence,
                   MAX(confidence) as max_confidence
            FROM detections 
            GROUP BY object_class 
            ORDER BY count DESC
        """, conn)
        
        # Temporal distribution
        hourly_dist = pd.read_sql_query("""
            SELECT strftime('%H', timestamp) as hour, 
                   COUNT(*) as count
            FROM detections 
            GROUP BY hour
            ORDER BY hour
        """, conn)
        
        # Spatial distribution (if GPS available)
        spatial_stats = pd.read_sql_query("""
            SELECT 
                COUNT(*) as total_with_gps,
                AVG(altitude) as avg_altitude,
                MIN(altitude) as min_altitude,
                MAX(altitude) as max_altitude,
                AVG(ground_speed) as avg_speed
            FROM detections 
            WHERE latitude != 0
        """, conn)
        
        conn.close()
        
        return {
            'class_counts': class_counts,
            'hourly_distribution': hourly_dist,
            'spatial_stats': spatial_stats
        }
    
    def plot_comprehensive_analysis(self):
        """Create comprehensive analysis plots"""
        df = self.get_all_detections()
        
        if df.empty:
            print("No detections to plot")
            return
        
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Create figure with subplots
        fig = plt.figure(figsize=(16, 12))
        
        # 1. Detections over time
        ax1 = plt.subplot(3, 3, 1)
        detections_per_frame = df.groupby('frame_number').size()
        ax1.plot(detections_per_frame.index, detections_per_frame.values, 
                color='blue', linewidth=1)
        ax1.set_xlabel('Frame Number')
        ax1.set_ylabel('Detections')
        ax1.set_title('Detections Over Time')
        ax1.grid(True, alpha=0.3)
        
        # 2. Class distribution
        ax2 = plt.subplot(3, 3, 2)
        class_counts = df['object_class'].value_counts().head(10)
        ax2.barh(class_counts.index, class_counts.values, color='green')
        ax2.set_xlabel('Count')
        ax2.set_title('Top 10 Detected Objects')
        ax2.invert_yaxis()
        
        # 3. Confidence distribution
        ax3 = plt.subplot(3, 3, 3)
        ax3.hist(df['confidence'], bins=20, color='orange', edgecolor='black')
        ax3.axvline(df['confidence'].mean(), color='red', linestyle='--', 
                   label=f'Mean: {df["confidence"].mean():.2f}')
        ax3.set_xlabel('Confidence')
        ax3.set_ylabel('Frequency')
        ax3.set_title('Confidence Distribution')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 4. Altitude distribution (if available)
        if df['altitude'].sum() > 0:
            ax4 = plt.subplot(3, 3, 4)
            df_gps = df[df['altitude'] > 0]
            ax4.plot(df_gps['frame_number'], df_gps['altitude'], 
                    color='purple', linewidth=1)
            ax4.set_xlabel('Frame Number')
            ax4.set_ylabel('Altitude (m)')
            ax4.set_title('Flight Altitude Profile')
            ax4.grid(True, alpha=0.3)
        
        # 5. Speed over time (if available)
        if df['ground_speed'].sum() > 0:
            ax5 = plt.subplot(3, 3, 5)
            df_gps = df[df['ground_speed'] > 0]
            ax5.plot(df_gps['frame_number'], df_gps['ground_speed'], 
                    color='brown', linewidth=1)
            ax5.set_xlabel('Frame Number')
            ax5.set_ylabel('Speed (m/s)')
            ax5.set_title('Ground Speed Profile')
            ax5.grid(True, alpha=0.3)
        
        # 6. Battery voltage over time (if available)
        if df['battery_voltage'].sum() > 0:
            ax6 = plt.subplot(3, 3, 6)
            df_bat = df[df['battery_voltage'] > 0]
            ax6.plot(df_bat['frame_number'], df_bat['battery_voltage'], 
                    color='red', linewidth=1)
            ax6.set_xlabel('Frame Number')
            ax6.set_ylabel('Voltage (V)')
            ax6.set_title('Battery Voltage')
            ax6.grid(True, alpha=0.3)
        
        # 7. Detection size distribution
        ax7 = plt.subplot(3, 3, 7)
        ax7.hist(df['area'], bins=30, color='cyan', edgecolor='black')
        ax7.set_xlabel('Bounding Box Area (pixels²)')
        ax7.set_ylabel('Frequency')
        ax7.set_title('Detection Size Distribution')
        ax7.grid(True, alpha=0.3)
        
        # 8. Hourly detection pattern
        ax8 = plt.subplot(3, 3, 8)
        df['hour'] = df['timestamp'].dt.hour
        hourly = df.groupby('hour').size()
        ax8.bar(hourly.index, hourly.values, color='magenta', edgecolor='black')
        ax8.set_xlabel('Hour of Day')
        ax8.set_ylabel('Detections')
        ax8.set_title('Detection Pattern by Hour')
        ax8.grid(True, alpha=0.3, axis='y')
        
        # 9. GPS track (if available)
        if df['latitude'].sum() != 0:
            ax9 = plt.subplot(3, 3, 9)
            df_gps = df[df['latitude'] != 0]
            scatter = ax9.scatter(df_gps['longitude'], df_gps['latitude'], 
                                c=df_gps['altitude'], cmap='viridis', 
                                s=10, alpha=0.6)
            ax9.set_xlabel('Longitude')
            ax9.set_ylabel('Latitude')
            ax9.set_title('GPS Track (colored by altitude)')
            plt.colorbar(scatter, ax=ax9, label='Altitude (m)')
        
        plt.tight_layout()
        plt.savefig('detection_analysis.png', dpi=300, bbox_inches='tight')
        print("✓ Comprehensive analysis saved: detection_analysis.png")
        plt.show()
    
    def plot_detections_over_time(self):
        """Simple plot of detections timeline"""
        df = self.get_all_detections()
        
        if df.empty:
            print("No detections to plot")
            return
        
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        plt.figure(figsize=(12, 6))
        
        # Plot detections by frame
        plt.subplot(2, 1, 1)
        frame_counts = df.groupby('frame_number').size()
        plt.plot(frame_counts.index, frame_counts.values)
        plt.xlabel('Frame Number')
        plt.ylabel('Detections per Frame')
        plt.title('Detections Over Time')
        plt.grid(True)
        
        # Plot by class
        plt.subplot(2, 1, 2)
        class_counts = df['object_class'].value_counts()
        plt.bar(class_counts.index, class_counts.values)
        plt.xlabel('Object Class')
        plt.ylabel('Count')
        plt.title('Detection Distribution by Class')
        plt.xticks(rotation=45, ha='right')
        
        plt.tight_layout()
        plt.savefig('detection_timeline.png', dpi=300, bbox_inches='tight')
        print("✓ Timeline saved: detection_timeline.png")
        plt.show()
    
    def export_to_csv(self, filename="detections_export.csv"):
        """Export detections to CSV"""
        df = self.get_all_detections()
        df.to_csv(filename, index=False)
        print(f"✓ Exported {len(df)} detections to {filename}")
        return filename
    
    def export_to_json(self, filename="detections_export.json"):
        """Export detections to JSON"""
        df = self.get_all_detections()
        df.to_json(filename, orient='records', indent=2)
        print(f"✓ Exported {len(df)} detections to {filename}")
        return filename
    
    def export_to_excel(self, filename="detections_export.xlsx"):
        """Export detections to Excel with multiple sheets"""
        df = self.get_all_detections()
        sessions = self.get_session_summary()
        stats = self.get_detection_stats()
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='All Detections', index=False)
            sessions.to_excel(writer, sheet_name='Sessions', index=False)
            stats['class_counts'].to_excel(writer, sheet_name='By Class', index=False)
            
            if not stats['hourly_distribution'].empty:
                stats['hourly_distribution'].to_excel(writer, sheet_name='Hourly', index=False)
        
        print(f"✓ Exported to Excel: {filename}")
        return filename
    
    def generate_report(self):
        """Generate comprehensive text report"""
        print("\n" + "="*70)
        print("DRONE DETECTION ANALYSIS REPORT")
        print("="*70 + "\n")
        
        # Session info
        sessions = self.get_session_summary()
        if not sessions.empty:
            print(f"Total Sessions: {len(sessions)}")
            print(f"Total Frames Processed: {sessions['total_frames'].sum()}")
            print(f"Total Detections: {sessions['total_detections'].sum()}")
            
            latest = sessions.iloc[-1]
            print(f"\nLatest Session:")
            print(f"  Start: {latest['start_time']}")
            print(f"  End: {latest['end_time']}")
            print(f"  Detections: {latest['total_detections']}")
        
        # Detection stats
        stats = self.get_detection_stats()
        
        print("\n\nDETECTIONS BY CLASS:")
        print("-" * 70)
        if not stats['class_counts'].empty:
            print(stats['class_counts'].to_string(index=False))
        
        # Overall statistics
        df = self.get_all_detections()
        if not df.empty:
            print(f"\n\nOVERALL STATISTICS:")
            print("-" * 70)
            print(f"Average Confidence: {df['confidence'].mean():.3f}")
            print(f"Min Confidence: {df['confidence'].min():.3f}")
            print(f"Max Confidence: {df['confidence'].max():.3f}")
            print(f"Std Confidence: {df['confidence'].std():.3f}")
            
            # GPS statistics
            if df['latitude'].sum() != 0:
                df_gps = df[df['latitude'] != 0]
                spatial = stats['spatial_stats'].iloc[0]
                
                print(f"\n\nSPATIAL STATISTICS:")
                print("-" * 70)
                print(f"Detections with GPS: {int(spatial['total_with_gps'])}")
                print(f"Average Altitude: {spatial['avg_altitude']:.1f}m")
                print(f"Altitude Range: {spatial['min_altitude']:.1f}m - {spatial['max_altitude']:.1f}m")
                print(f"Average Speed: {spatial['avg_speed']:.1f} m/s")
                
                print(f"\nBounding Box:")
                print(f"  North: {df_gps['latitude'].max():.6f}")
                print(f"  South: {df_gps['latitude'].min():.6f}")
                print(f"  East: {df_gps['longitude'].max():.6f}")
                print(f"  West: {df_gps['longitude'].min():.6f}")
            
            # Recent detections
            print(f"\n\nRECENT DETECTIONS (Last 10):")
            print("-" * 70)
            recent = df.tail(10)[['timestamp', 'object_class', 'confidence', 
                                  'latitude', 'longitude', 'altitude']]
            print(recent.to_string(index=False))
        
        print("\n" + "="*70 + "\n")
    
    def search_detections(self, class_name=None, min_confidence=0.0, 
                         start_frame=None, end_frame=None,
                         min_altitude=None, max_altitude=None):
        """Search detections with filters"""
        conn = sqlite3.connect(self.db_path)
        
        query = "SELECT * FROM detections WHERE confidence >= ?"
        params = [min_confidence]
        
        if class_name:
            query += " AND object_class = ?"
            params.append(class_name)
        
        if start_frame is not None:
            query += " AND frame_number >= ?"
            params.append(start_frame)
        
        if end_frame is not None:
            query += " AND frame_number <= ?"
            params.append(end_frame)
        
        if min_altitude is not None:
            query += " AND altitude >= ?"
            params.append(min_altitude)
        
        if max_altitude is not None:
            query += " AND altitude <= ?"
            params.append(max_altitude)
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        
        return df
    
    def delete_old_data(self, days_old=30):
        """Delete detections older than specified days"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days_old)
        
        cursor.execute("""
            DELETE FROM detections 
            WHERE timestamp < ?
        """, (cutoff_date.isoformat(),))
        
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        
        print(f"✓ Deleted {deleted} old detections")
        return deleted


if __name__ == "__main__":
    print("Database Viewer Module")
    print("\nUsage:")
    print("  analyzer = DetectionAnalyzer('flight_data.db')")
    print("  analyzer.generate_report()")
    print("  analyzer.plot_comprehensive_analysis()")
