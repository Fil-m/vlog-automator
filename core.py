import os
import subprocess
import json
import sqlite3
from db import init_db, DB_NAME

class VideoScanner:
    def __init__(self, db_path=DB_NAME):
        self.db_path = db_path
        init_db(self.db_path)

    def get_video_metadata(self, file_path):
        """Extracts duration and other metadata using ffprobe."""
        try:
            cmd = [
                'ffprobe', 
                '-v', 'quiet', 
                '-print_format', 'json', 
                '-show_format', 
                '-show_streams', 
                file_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            data = json.loads(result.stdout)
            
            duration = float(data['format']['duration'])
            file_size = int(data['format']['size'])
            filename = os.path.basename(file_path)
            
            return {
                'filename': filename,
                'duration': duration,
                'file_size': file_size
            }
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            return None

    def scan_folder(self, folder_path):
        """Scans folder for video files and adds them to DB."""
        video_extensions = ('.mp4', '.mov', '.mkv', '.avi')
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        indexed_count = 0
        for root, _, files in os.walk(folder_path):
            for file in files:
                if file.lower().endswith(video_extensions):
                    full_path = os.path.abspath(os.path.join(root, file))
                    
                    # Check if already indexed
                    cursor.execute('SELECT id FROM clips WHERE file_path = ?', (full_path,))
                    if cursor.fetchone():
                        continue
                        
                    metadata = self.get_video_metadata(full_path)
                    if metadata:
                        cursor.execute('''
                            INSERT INTO clips (file_path, filename, duration, file_size)
                            VALUES (?, ?, ?, ?)
                        ''', (full_path, metadata['filename'], metadata['duration'], metadata['file_size']))
                        indexed_count += 1
        
        conn.commit()
        conn.close()
        print(f"Scanning complete. Indexed {indexed_count} new files.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        scanner = VideoScanner()
        scanner.scan_folder(sys.argv[1])
    else:
        print("Usage: python core.py <folder_path>")
