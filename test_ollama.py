import requests
import json
import sqlite3

OLLAMA_URL = "http://localhost:11434/api/generate"

def test_analysis():
    conn = sqlite3.connect('vlog_metadata.db')
    cursor = conn.cursor()
    cursor.execute('SELECT clip_id, start_time, end_time, text FROM transcripts LIMIT 20')
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        print("No transcripts found.")
        return
        
    transcript_text = ""
    for r in rows:
        transcript_text += f"[{r[1]}-{r[2]}] {r[3]}\n"
        
    prompt = f"""
    Analyze the following video transcript for a vlog. 
    Identify the most interesting moments, key topics, and potential 'hooks'.
    Provide a JSON response with a list of 'moments', each having 'start_time', 'end_time', 'description', and 'tags'.
    
    Transcript:
    {transcript_text}
    
    Response format:
    {{
        "moments": [
            {{"start_time": 0.0, "end_time": 10.0, "description": "Intro", "tags": ["intro", "hook"]}}
        ]
    }}
    """
    
    print("Sending request to Ollama...")
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": "llama3.2:3b",
            "prompt": prompt,
            "stream": False,
            "format": "json"
        })
        print(f"Status: {response.status_code}")
        print("Raw Response:", response.text)
        resp_json = response.json()
        print("Parsed JSON:", resp_json)
        
        if 'response' in resp_json:
            inner_json = json.loads(resp_json['response'])
            print("Internal Moments:", inner_json)
        else:
            print("No 'response' key in Ollama output.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_analysis()
