import sqlite3
import os

def generate_report(db_path, output_report):
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all clips
        cursor.execute('SELECT id, filename, file_path FROM clips')
        clips = cursor.fetchall()
        
        report_content = "# Video Analysis Report\n\n"
        report_content += "Цей звіт містить розшифровку та результати AI-аналізу для всіх оброблених відео.\n\n"
        
        for clip_id, filename, file_path in clips:
            report_content += f"## {filename}\n"
            report_content += f"**Шлях до файлу**: `{file_path}`\n\n"
            
            # Get transcripts
            report_content += "### 📝 Розшифровка (Transcript)\n"
            cursor.execute('SELECT start_time, end_time, text FROM transcripts WHERE clip_id = ? ORDER BY start_time', (clip_id,))
            transcripts = cursor.fetchall()
            if transcripts:
                for start, end, text in transcripts:
                    report_content += f"- **[{start:.2f}s - {end:.2f}s]** {text}\n"
            else:
                report_content += "*Транскрипт відсутній*\n"
                
            # Get moments
            report_content += "\n### 🎬 AI-Моменти (Key Moments)\n"
            cursor.execute('SELECT start_time, end_time, description, tags FROM moments WHERE clip_id = ? ORDER BY start_time', (clip_id,))
            moments = cursor.fetchall()
            if moments:
                for start, end, desc, tags in moments:
                    report_content += f"- **{desc}**\n"
                    report_content += f"  - Час: `{start:.2f}s - {end:.2f}s`\n"
                    report_content += f"  - Теги: _{tags}_\n"
            else:
                report_content += "*Моменти не знайдено*\n"
                
            report_content += "\n---\n\n"
            
        conn.close()
        
        with open(output_report, 'w', encoding='utf-8') as f:
            f.write(report_content)
            
        print(f"Report successfully generated at: {output_report}")
        
    except Exception as e:
        print(f"Error generating report: {e}")

if __name__ == "__main__":
    generate_report('vlog_metadata.db', 'video_analysis_report.md')
