import sqlite3
import os
import xml.etree.ElementTree as ET

def format_srt_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def create_diagnosis_fcpxml(db_path, output_path):
    # The manually selected moments for the Germany Diagnosis scenario, updated per user's request
    selected_scenes = [
        {"filename": "PXL_20260219_083533614.mp4", "start": 7.0, "end": 20.0, "name": "Autistic Birds at the beginning"},
        {"filename": "PXL_20260219_084237973.mp4", "start": 0.0, "end": 21.0, "name": "Exiting first clinic / walking to the next"},
        {"filename": "PXL_20260219_085520346.mp4", "start": 0.0, "end": 15.0, "name": "Meeting good people who guide"},
        {"filename": "PXL_20260219_084859145.mp4", "start": 6.0, "end": 24.0, "name": "Arriving at the second German clinic (better than Kyiv)"},
        {"filename": "PXL_20260220_090644453.mp4", "start": 0.0, "end": 50.0, "name": "Doctor visit & prescription"},
        {"filename": "PXL_20260220_090644453.mp4", "start": 172.0, "end": 223.0, "name": "Meds side effects"},
        {"filename": "PXL_20260220_090644453.mp4", "start": 81.0, "end": 160.0, "name": "Problem scale & stats"},
        {"filename": "PXL_20260220_090644453.mp4", "start": 277.0, "end": 324.0, "name": "Call to action"}
    ]
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Base FCPXML structure
    fcpxml = ET.Element('fcpxml', version='1.10')
    resources = ET.SubElement(fcpxml, 'resources')
    
    fps = 30 # Default assumption
    format_resource = ET.SubElement(resources, 'format', 
                                  id='r1', 
                                  name='FFVideoFormat1080p30', 
                                  frameDuration=f'100/{fps*100}s')
                                  
    library = ET.SubElement(fcpxml, 'library')
    event = ET.SubElement(library, 'event', name='Diagnosis Vlog')
    project = ET.SubElement(event, 'project', name='Diagnosis Rough Cut')
    sequence = ET.SubElement(project, 'sequence', format='r1', tcStart='0s', tcFormat='NDF')
    spine = ET.SubElement(sequence, 'spine')
    
    current_time = 0.0
    resource_ids = {}
    r_idx = 2
    
    srt_content = ""
    srt_index = 1
    
    for scene in selected_scenes:
        cursor.execute('SELECT id, file_path, duration FROM clips WHERE filename = ?', (scene['filename'],))
        row = cursor.fetchone()
        
        if not row:
            print(f"Warning: Clip {scene['filename']} not found in DB.")
            continue
            
        clip_id, f_path, duration = row
        f_url = "file://localhost/" + f_path.replace("\\", "/").replace(":", "%3A").replace(" ", "%20")
        
        if clip_id not in resource_ids:
            res_id = f'r{r_idx}'
            ET.SubElement(resources, 'asset', 
                          id=res_id, 
                          name=scene['filename'], 
                          src=f_url, 
                          start='0s', 
                          duration=f'{int(duration * fps)}00/{fps*100}s', 
                          hasVideo='1', 
                          hasAudio='1')
            resource_ids[clip_id] = res_id
            r_idx += 1
            
        asset_id = resource_ids[clip_id]
        
        # Calculate times based on 30fps
        start_frames = int(scene['start'] * fps)
        dur_frames = int((scene['end'] - scene['start']) * fps)
        
        video_clip = ET.SubElement(spine, 'asset-clip', 
                                 ref=asset_id,
                                 name=f"{scene['name']} ({scene['filename']})",
                                 offset=f'{int(current_time * fps)}00/{fps*100}s',
                                 start=f'{start_frames}00/{fps*100}s',
                                 duration=f'{dur_frames}00/{fps*100}s')
                                 
        # Subtitle extraction logic
        cursor.execute('''
            SELECT start_time, end_time, text FROM transcripts 
            WHERE clip_id = ? AND start_time < ? AND end_time > ?
        ''', (clip_id, scene['end'], scene['start']))
        
        for t_start, t_end, text in cursor.fetchall():
            # Find the overlapping portion of the transcript within the scene's time window
            seg_start = max(scene['start'], t_start)
            seg_end = min(scene['end'], t_end)
            if seg_end - seg_start < 0.2: # Skip very tiny fragments
                continue
            
            # Map the audio time to the master sequence timeline
            seq_start = current_time + (seg_start - scene['start'])
            seq_end = current_time + (seg_end - scene['start'])
            
            srt_content += f"{srt_index}\n"
            srt_content += f"{format_srt_time(seq_start)} --> {format_srt_time(seq_end)}\n"
            srt_content += f"{text}\n\n"
            srt_index += 1

        current_time += (scene['end'] - scene['start'])
        
    conn.close()
    
    # Write FCPXML
    tree = ET.ElementTree(fcpxml)
    tree.write(output_path, encoding='utf-8', xml_declaration=True)
    print(f"FCPXML generated at {output_path}")
    
    # Write SRT File
    srt_path = output_path.replace(".fcpxml", ".srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(srt_content)
    print(f"Subtitles (SRT) generated at {srt_path}")

if __name__ == "__main__":
    create_diagnosis_fcpxml('vlog_metadata.db', 'vlog_diagnosis.fcpxml')
