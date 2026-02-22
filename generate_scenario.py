import sqlite3
import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"

def generate_scenario(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all identified moments with context
    cursor.execute('''
        SELECT m.description, m.tags, c.filename, m.start_time, m.end_time, c.file_path
        FROM moments m 
        JOIN clips c ON m.clip_id = c.id
    ''')
    moments = cursor.fetchall()
    
    # Also get some transcripts for deeper context
    cursor.execute('SELECT text FROM transcripts LIMIT 100')
    transcripts = cursor.fetchall()
    
    conn.close()
    
    content_summary = "Moments analysis:\n"
    for m in moments:
        content_summary += f"- {m[2]} ({m[3]}-{m[4]}): {m[0]} (Tags: {m[1]})\n"
        
    transcript_samples = "\nTranscript samples:\n" + "\n".join([t[0] for t in transcripts[:50]])
    
    prompt = f"""
    You are a professional YouTube scriptwriter. Based on the available video clips below, create a compelling 5-10 minute vlog scenario/script.
    Topic: "How I am building/approaching my diagnosis" (process of self-discovery, medical steps, reflections on mental health, ADHD/Autism).
    
    CRITICAL INSTRUCTION: NOT ALL CLIPS ARE RELEVANT. The user recorded many random videos. 
    You MUST IGNORE any clips and transcripts related to food, cooking, stomach issues, weight loss, or irrelevant daily tasks. 
    ONLY USE clips that are directly related to mental health, psychology, self-discovery, doctor visits, or the emotional state regarding the diagnosis. IF a clip is about food, completely ignore it. Have the vlog focus purely on the diagnosis journey.
    
    Available material (Moments):
    {content_summary}
    
    {transcript_samples}
    
    The script should:
    1. Have a strong hook using available RELEVANT clips.
    2. Follow a logical narrative arc: The problem -> The investigation -> The insights -> The next steps.
    3. Mentions specific filenames and timestamps (start-end) for the editor (DaVinci Resolve) so they know which clip to use for each scene. ONLY reference clips provided in the "Available material".
    4. Maintain a personal, authentic, and slightly vulnerable tone typical for a personal vlog.
    5. Be in Ukrainian (as requested by the user).
    
    Format of the output:
    # Scenario: [Title]
    **Scene 1: [Name]**
    - Script: [Text to speak]
    - Visuals: [Filename] ([start]-[end])
    ...
    """

    
    print("Generating scenario with Ollama (this may take a minute)...")
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": "llama3.2:3b",
            "prompt": prompt,
            "stream": False
        })
        response.raise_for_status()
        scenario_text = response.json()['response']
        
        with open('vlog_scenario_diagnosis.md', 'w', encoding='utf-8') as f:
            f.write(scenario_text)
            
        print("Scenario generated: vlog_scenario_diagnosis.md")
        return scenario_text
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    generate_scenario('vlog_metadata.db')
