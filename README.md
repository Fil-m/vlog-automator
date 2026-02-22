# Vlog Automator 🎬🤖

An automated "rough cut" (fish) generation tool for DaVinci Resolve that uses AI to transcribe, analyze, and select the best moments from your raw video footage.  
Now featuring **Visual Intelligence (v2.0)**: Combines audio transcripts with visual context (frames analyzed by a Vision LLM) to truly understand the scene.

## Key Features

1. **Auto-Transcription**: Uses `faster-whisper` to reliably transcribe speech (e.g., Ukrainian/Russian).
2. **Visual Frame Extraction**: Uses FFmpeg to extract frames every 10 seconds.
3. **Vision LLM Analysis**: Uses `moondream` (via Ollama) to describe the visual context of each frame.
4. **AI Scene Detection**: Uses `llama3.2:3b` (via Ollama) to find interesting moments, hooks, and topics by reading both the audio transcript and the visual descriptions.
5. **DaVinci FCPXML Export**: Generates a `.fcpxml` timeline with sequenced clips AND a perfectly synced `.srt` subtitle file.

## Prerequisites

1. **Python 3.10+**
2. **FFmpeg**: Must be installed and available in your system's `PATH`.
3. **Ollama**: Must be installed and running locally (`http://localhost:11434`).
    - You need to download two models:
        ```bash
        ollama pull llama3.2:3b
        ollama pull moondream
        ```

## Installation

1. Clone this repository:
    ```bash
    git clone https://github.com/Fil-m/vlog-automator.git
    cd vlog-automator
    ```
2. Install Python dependencies:
    ```bash
    pip install faster-whisper requests
    ```

## Usage Workflow

The process is divided into two main tools/scripts.

### 1. Index and Analyze (Database Population)

First, let the tool scan your videos, transcribe the audio, analyze the frames, and identify the key moments.

```bash
# Scan a folder of raw videos and add metadata to SQLite
python cli.py index D:\path\to\your\videos

# Run the heavy AI pipeline: Transcribe -> Extract Frames -> Moondream Vision -> Llama 3.2 Analysis
python cli.py analyze
```
*Note: This process stores all data in a local `vlog_metadata.db` SQLite database.*

### 2. Generate Final Cut 

You can use the general generation script to create an FCPXML from queried tags, or use custom scripts to stitch together specific moments.

We provide a custom script pattern `create_diagnosis_fcpxml.py` as an example to manually select highly accurate timestamps and generate a synced DaVinci timeline:

```bash
python create_diagnosis_fcpxml.py
```

This will output:
- `vlog_diagnosis.fcpxml` — Your video timeline.
- `vlog_diagnosis.srt` — Perfectly timed subtitles for your sequence.

### 3. Import to DaVinci Resolve

1. Open DaVinci Resolve.
2. Go to **File > Import > Timeline...** and choose your generated `.fcpxml` file.
3. Switch to the **Edit** page.
4. Drag and drop your generated `.srt` file into the timeline to automatically create a Subtitle Track over your video.

## License
MIT
