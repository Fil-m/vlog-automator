import sqlite3
import os
from analyzer import VideoAnalyzer

def test_visual_analysis():
    # Setup test DB
    test_db = 'test_visual.db'
    if os.path.exists(test_db):
        os.remove(test_db)
        
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE clips (id INTEGER PRIMARY KEY AUTOINCREMENT, file_path TEXT, filename TEXT, duration REAL)''')
    cursor.execute('''CREATE TABLE transcripts (id INTEGER PRIMARY KEY AUTOINCREMENT, clip_id INTEGER, start_time REAL, end_time REAL, text TEXT, FOREIGN KEY(clip_id) REFERENCES clips(id))''')
    cursor.execute('''CREATE TABLE visual_context (id INTEGER PRIMARY KEY AUTOINCREMENT, clip_id INTEGER, timestamp_sec REAL, description TEXT, FOREIGN KEY(clip_id) REFERENCES clips(id))''')
    cursor.execute('''CREATE TABLE moments (id INTEGER PRIMARY KEY AUTOINCREMENT, clip_id INTEGER, start_time REAL, end_time REAL, description TEXT, tags TEXT, FOREIGN KEY(clip_id) REFERENCES clips(id))''')
    
    # Insert one test video (use a short one)
    test_video = r"d:\dev\video\PXL_20260219_065124165.mp4" # 15 seconds long
    cursor.execute('INSERT INTO clips (file_path, filename, duration) VALUES (?, ?, ?)', (test_video, "PXL_20260219_065124165.mp4", 15.0))
    conn.commit()
    conn.close()
    
    # Run analyzer
    analyzer = VideoAnalyzer()
    print("Running combined analysis test...")
    analyzer.process_clips_in_db(test_db)
    
    # Print results
    print("\n--- TEST RESULTS ---")
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    
    print("\nVisual Context:")
    cursor.execute('SELECT timestamp_sec, description FROM visual_context')
    for row in cursor.fetchall():
        print(f"[{row[0]}s]: {row[1]}")
        
    print("\nMoments:")
    cursor.execute('SELECT start_time, end_time, description, tags FROM moments')
    for row in cursor.fetchall():
        print(f"[{row[0]}-{row[1]}s]: {row[2]} (Tags: {row[3]})")
        
    conn.close()

if __name__ == "__main__":
    test_visual_analysis()
