import os
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime

class FCPXMLGenerator:
    def __init__(self, project_name="VlogRoughCut"):
        self.project_name = project_name
        self.version = "1.10"

    def create_fcpxml(self, clips_data, output_path):
        """
        clips_data: list of dicts {file_path, start_time, end_time, duration}
        """
        root = ET.Element("fcpxml", version=self.version)
        resources = ET.SubElement(root, "resources")
        
        # Add assets to resources
        asset_map = {}
        for i, clip in enumerate(clips_data):
            file_path = clip['file_path']
            if file_path not in asset_map:
                asset_id = f"r{i+1}"
                asset_map[file_path] = asset_id
                
                # We need frame rate and duration in FCPXML format (e.g. 100/1s)
                # For simplicity, assuming 24fps if not specified
                duration_str = f"{int(clip['duration'] * 2400)}/2400s"
                
                asset = ET.SubElement(resources, "asset", 
                                     id=asset_id, 
                                     name=os.path.basename(file_path),
                                     src=f"file:///{file_path.replace('\\', '/')}",
                                     start="0s",
                                     duration=duration_str,
                                     hasVideo="1",
                                     hasAudio="1")
        
        library = ET.SubElement(root, "library")
        event = ET.SubElement(library, "event", name=self.project_name)
        project = ET.SubElement(event, "project", name=self.project_name)
        sequence = ET.SubElement(project, "sequence", duration="0s", format="r1") # Format ref needs to be real
        spine = ET.SubElement(sequence, "spine")
        
        # Add clips to spine (timeline)
        for clip in clips_data:
            asset_id = asset_map[clip['file_path']]
            offset = "0s" # Simplification: sequence clips
            start = f"{int(clip['start_time'] * 2400)}/2400s"
            duration = f"{int((clip['end_time'] - clip['start_time']) * 2400)}/2400s"
            
            video_ref = ET.SubElement(spine, "asset-clip", 
                                     name=os.path.basename(clip['file_path']),
                                     ref=asset_id,
                                     offset=offset,
                                     start=start,
                                     duration=duration)
        
        tree = ET.ElementTree(root)
        with open(output_path, "wb") as f:
            f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n')
            tree.write(f, encoding="UTF-8", xml_declaration=False)
        
        print(f"FCPXML generated at {output_path}")

def generate_session_from_db(db_path, output_xml, query=None):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Query moments based on some criteria (e.g. specific tags or just all)
    if query:
        cursor.execute('''
            SELECT c.file_path, m.start_time, m.end_time, c.duration 
            FROM moments m 
            JOIN clips c ON m.clip_id = c.id
            WHERE m.description LIKE ? OR m.tags LIKE ?
        ''', (f'%{query}%', f'%{query}%'))
    else:
        cursor.execute('''
            SELECT c.file_path, m.start_time, m.end_time, c.duration 
            FROM moments m 
            JOIN clips c ON m.clip_id = c.id
        ''')
        
    rows = cursor.fetchall()
    clips_data = []
    for r in rows:
        clips_data.append({
            'file_path': r[0],
            'start_time': r[1],
            'end_time': r[2],
            'duration': r[3]
        })
        
    conn.close()
    
    if not clips_data:
        print("No moments found to generate session.")
        return
        
    gen = FCPXMLGenerator()
    gen.create_fcpxml(clips_data, output_xml)

if __name__ == "__main__":
    generate_session_from_db("vlog_metadata.db", "test_session.fcpxml")
