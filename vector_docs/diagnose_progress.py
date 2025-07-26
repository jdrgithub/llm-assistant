import json
import os
from pathlib import Path
from datetime import datetime

def check_current_state():
    """Check if there's any existing progress that can be salvaged"""
    
    print("Diagnosing current ingestion state...")
    
    # Check for data directory
    data_dir = Path("./data")
    if data_dir.exists():
        print(f"Data directory exists: {data_dir}")
        
        # Check for checkpoint file
        checkpoint_file = data_dir / "processed_files.json"
        if checkpoint_file.exists():
            with open(checkpoint_file, 'r') as f:
                processed_files = json.load(f)
            print(f"Found checkpoint with {len(processed_files)} processed files")
            for file in processed_files[:5]:  # Show first 5
                print(f"  - {file}")
            if len(processed_files) > 5:
                print(f"  ... and {len(processed_files) - 5} more")
        else:
            print("No checkpoint file found")
            
        # Check for Chroma database
        chroma_dir = data_dir / "chroma"
        if chroma_dir.exists():
            print(f"Chroma database exists: {chroma_dir}")
            # Count files in chroma directory
            chroma_files = list(chroma_dir.rglob("*"))
            print(f"  - Contains {len(chroma_files)} files")
        else:
            print("No Chroma database found")
            
        # Check for log file
        log_file = data_dir / "embed.log"
        if log_file.exists():
            print(f"Log file exists: {log_file}")
            # Show last few lines
            with open(log_file, 'r') as f:
                lines = f.readlines()
            print(f"  - Contains {len(lines)} log entries")
            if lines:
                print("  - Last few entries:")
                for line in lines[-3:]:
                    print(f"    {line.strip()}")
        else:
            print("No log file found")
    else:
        print("No data directory found - starting fresh")
    
    # Check for docs directory
    docs_dir = Path("./docs")
    if docs_dir.exists():
        files = list(docs_dir.rglob("*"))
        json_files = [f for f in files if f.is_file() and f.suffix.lower() == '.json']
        print(f"\nFound {len(files)} total files in docs directory")
        print(f"Found {len(json_files)} JSON files")
        
        for json_file in json_files:
            file_size = json_file.stat().st_size
            print(f"  - {json_file.name}: {file_size:,} bytes ({file_size / 1024 / 1024:.1f} MB)")
            
            # Try to parse the JSON structure
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, list):
                    print(f"    - Contains {len(data)} conversation objects")
                    if data:
                        # Show structure of first conversation
                        first_conv = data[0]
                        print(f"    - First conversation: {first_conv.get('title', 'Untitled')}")
                        mapping = first_conv.get('mapping', {})
                        print(f"    - Contains {len(mapping)} message mappings")
                elif isinstance(data, dict):
                    print(f"    - Single JSON object with keys: {list(data.keys())}")
            except Exception as e:
                print(f"    - Error parsing JSON: {e}")
    else:
        print("No docs directory found")

def estimate_processing_time():
    """Estimate how long processing will take based on file sizes"""
    docs_dir = Path("./docs")
    if not docs_dir.exists():
        return
    
    total_size = 0
    json_files = []
    
    for file in docs_dir.rglob("*.json"):
        if file.is_file():
            size = file.stat().st_size
            total_size += size
            json_files.append((file, size))
    
    if not json_files:
        return
    
    print(f"\nProcessing time estimation:")
    print(f"Total JSON files: {len(json_files)}")
    print(f"Total size: {total_size / 1024 / 1024:.1f} MB")
    
    # Rough estimate: 1MB = ~1 minute processing time
    estimated_minutes = total_size / 1024 / 1024
    print(f"Estimated processing time: {estimated_minutes:.0f} minutes")
    print(f"Estimated processing time: {estimated_minutes / 60:.1f} hours")

if __name__ == "__main__":
    check_current_state()
    estimate_processing_time() 