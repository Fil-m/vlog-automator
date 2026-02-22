import sqlite3
import os

DB_NAME = "vlog_metadata.db"

def init_db(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Clips table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS clips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_path TEXT UNIQUE,
        filename TEXT,
        duration REAL,
        file_size INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Transcripts table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS transcripts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        clip_id INTEGER,
        start_time REAL,
        end_time REAL,
        text TEXT,
        FOREIGN KEY (clip_id) REFERENCES clips (id)
    )
    ''')
    
    # Analysis results (scenes/moments)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS moments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        clip_id INTEGER,
        start_time REAL,
        end_time REAL,
        description TEXT,
        tags TEXT,
        relevance_score REAL,
        FOREIGN KEY (clip_id) REFERENCES clips (id)
    )
    ''')
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db(DB_NAME)
    print(f"Database {DB_NAME} initialized.")
