import os
import sqlite3
import subprocess
import base64
from faster_whisper import WhisperModel
import requests
import json

class VideoAnalyzer:
    def __init__(self, model_size="base", device="cpu", compute_type="int8"):
        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        self.ollama_url = "http://localhost:11434/api/generate"
        self.temp_frames_dir = os.path.join(os.getcwd(), "temp_frames")
        if not os.path.exists(self.temp_frames_dir):
            os.makedirs(self.temp_frames_dir)

    def extract_keyframes(self, file_path):
        """Extracts one frame every 10 seconds."""
        filename = os.path.basename(file_path).split('.')[0]
        output_pattern = os.path.join(self.temp_frames_dir, f"{filename}_%04d.jpg")
        
        # fps=1/10 means 1 frame every 10 seconds
        cmd = [
            'ffmpeg', '-y', '-i', file_path, 
            '-vf', 'fps=1/10', '-q:v', '2', output_pattern
        ]
        
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            # Find all generated frames
            frames = []
            for f in sorted(os.listdir(self.temp_frames_dir)):
                if f.startswith(filename) and f.endswith(".jpg"):
                    frame_path = os.path.join(self.temp_frames_dir, f)
                    # Calculate timestamp based on frame number (1st frame = 0s, 2nd = 10s, etc.)
                    frame_num = int(f.split('_')[-1].split('.')[0])
                    timestamp = (frame_num - 1) * 10.0
                    frames.append((timestamp, frame_path))
            return frames
        except subprocess.CalledProcessError as e:
            print(f"Error extracting frames from {file_path}: {e}")
            return []

    def analyze_frame_with_vlm(self, image_path):
        """Analyzes a single image frame using moondream vision model."""
        try:
            with open(image_path, "rb") as img_file:
                b64_image = base64.b64encode(img_file.read()).decode('utf-8')
            
            prompt = "Describe briefly what is happening in this image. Focus on actions, people, and the main subject."
            
            response = requests.post(self.ollama_url, json={
                "model": "moondream",
                "prompt": prompt,
                "images": [b64_image],
                "stream": False
            })
            response.raise_for_status()
            return response.json().get('response', '').strip()
        except Exception as e:
            print(f"Vision LLM error: {e}")
            return ""

    def transcribe_clip(self, file_path):
        """Transcribes video audio using faster-whisper."""
        # Enforcing Ukrainian language for better accuracy on mixed/slang speech
        segments, info = self.model.transcribe(file_path, beam_size=5, language="uk")
        results = []
        for segment in segments:
            results.append({
                'start': segment.start,
                'end': segment.end,
                'text': segment.text.strip()
            })
        return results

    def analyze_with_llm(self, combined_text):
        """Analyzes transcript and visual context using local Ollama instance."""
        prompt = f"""
        Analyze the following video content (transcripts and visual frame descriptions) for a vlog. 
        Identify the most interesting moments, key topics, and potential 'hooks'.
        Provide a JSON response with a list of 'moments', each having 'start_time', 'end_time', 'description', and 'tags'.
        
        Content:
        {combined_text}
        
        Response format:
        {{
            "moments": [
                {{"start_time": 0.0, "end_time": 10.0, "description": "Intro showing me in a park", "tags": ["intro", "hook", "park"]}}
            ]
        }}
        """
        
        try:
            response = requests.post(self.ollama_url, json={
                "model": "llama3.2:3b",
                "prompt": prompt,
                "stream": False,
                "format": "json"
            })
            response.raise_for_status()
            resp_json = response.json()
            if 'response' in resp_json:
                return json.loads(resp_json['response'])
            else:
                print(f"Ollama unexpected response: {resp_json}")
                return None
        except Exception as e:
            print(f"Ollama error: {e}")
            return None

    def process_clips_in_db(self, db_path):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, file_path FROM clips')
        clips = cursor.fetchall()
        
        for clip_id, file_path in clips:
            combined_text = ""
            
            # --- AUDIO CONTEXT ---
            cursor.execute('SELECT start_time, end_time, text FROM transcripts WHERE clip_id = ?', (clip_id,))
            existing_transcripts = cursor.fetchall()
            
            combined_text += "--- AUDIO TRANSCRIPT ---\n"
            if not existing_transcripts:
                print(f"Transcribing {file_path}...")
                transcript_segments = self.transcribe_clip(file_path)
                for seg in transcript_segments:
                    cursor.execute('''
                        INSERT INTO transcripts (clip_id, start_time, end_time, text)
                        VALUES (?, ?, ?, ?)
                    ''', (clip_id, seg['start'], seg['end'], seg['text']))
                    combined_text += f"[{seg['start']}-{seg['end']}] {seg['text']}\n"
            else:
                for start, end, text in existing_transcripts:
                    combined_text += f"[{start}-{end}] {text}\n"

            # --- VISUAL CONTEXT ---
            cursor.execute('SELECT timestamp_sec, description FROM visual_context WHERE clip_id = ? ORDER BY timestamp_sec', (clip_id,))
            existing_visuals = cursor.fetchall()
            
            combined_text += "\n--- VISUAL DESCRIPTIONS (every ~10s) ---\n"
            if not existing_visuals:
                print(f"Extracting frames from {file_path}...")
                frames = self.extract_keyframes(file_path)
                for timestamp, frame_path in frames:
                    print(f"  Analyzing frame at {timestamp}s...")
                    description = self.analyze_frame_with_vlm(frame_path)
                    
                    if description:
                        cursor.execute('''
                            INSERT INTO visual_context (clip_id, timestamp_sec, description)
                            VALUES (?, ?, ?)
                        ''', (clip_id, timestamp, description))
                        combined_text += f"[{timestamp}s] {description}\n"
                        
                    # Clean up extracted frame
                    try:
                        os.remove(frame_path)
                    except:
                        pass
            else:
                for timestamp, desc in existing_visuals:
                    combined_text += f"[{timestamp}s] {desc}\n"
            
            # --- FINAL ANALYSIS ---
            # Check if already analyzed
            cursor.execute('SELECT id FROM moments WHERE clip_id = ?', (clip_id,))
            if cursor.fetchone():
                print(f"Clip {file_path} already fully analyzed.")
                continue

            print(f"Analyzing combined content for {file_path} with LLM...")
            analysis = self.analyze_with_llm(combined_text)
            if analysis and 'moments' in analysis:
                for moment in analysis['moments']:
                    cursor.execute('''
                        INSERT INTO moments (clip_id, start_time, end_time, description, tags)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (clip_id, moment['start_time'], moment['end_time'], moment['description'], ",".join(moment.get('tags', []))))
                conn.commit() # Commit after each clip
        
        conn.close()

if __name__ == "__main__":
    analyzer = VideoAnalyzer()
    analyzer.process_clips_in_db("vlog_metadata.db")
