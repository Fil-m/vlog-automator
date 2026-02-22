import argparse
import sys
from core import VideoScanner
from analyzer import VideoAnalyzer
from generator import generate_session_from_db

def main():
    parser = argparse.ArgumentParser(description="Vlog Automator - DaVinci Resolve Workflow Tool")
    subparsers = parser.add_subparsers(dest="command")

    # Index command
    index_parser = subparsers.add_parser("index", help="Scan and index video files")
    index_parser.add_argument("path", help="Path to video folder")

    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Transcribe and analyze indexed clips")

    # Generate command
    gen_parser = subparsers.add_parser("generate", help="Generate FCPXML session")
    gen_parser.add_argument("--output", default="output.fcpxml", help="Output file path")
    gen_parser.add_argument("--query", help="Query to filter moments (e.g. 'intro')")

    args = parser.parse_args()

    if args.command == "index":
        scanner = VideoScanner()
        scanner.scan_folder(args.path)
    elif args.command == "analyze":
        analyzer = VideoAnalyzer()
        analyzer.process_clips_in_db("vlog_metadata.db")
    elif args.command == "generate":
        generate_session_from_db("vlog_metadata.db", args.output, args.query)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
