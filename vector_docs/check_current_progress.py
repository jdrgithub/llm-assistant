#!/usr/bin/env python3
"""
Check Current Progress Script

This script provides detailed information about the current state of document processing,
especially useful for large files that take a long time to process.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from enhanced_progress_tracker import EnhancedProgressTracker

def check_current_progress():
    """Check and display current processing progress"""
    print("Current Processing Status")
    print("=" * 50)
    
    # Check if there's an active progress tracker
    tracker = EnhancedProgressTracker()
    status = tracker.get_status_report()
    
    if status.get("status") == "processing":
        print(f"✅ Currently processing: {status['file']}")
        print()
        
        progress = status['progress']
        timing = status['timing']
        
        print(f"📊 Progress: {progress['percentage']:.1f}%")
        print(f"   Conversations processed: {progress['conversations_processed']:,} / {progress['total_conversations']:,}")
        print(f"   Current batch: {progress['current_batch']} / {progress['total_batches']}")
        print()
        
        print(f"⏱️  Timing:")
        print(f"   Started: {timing['started_at']}")
        print(f"   Elapsed: {timing['elapsed_time']}")
        print(f"   Estimated remaining: {timing['estimated_remaining']}")
        print(f"   Estimated completion: {timing['estimated_completion']}")
        print()
        
        # Calculate some additional stats
        if progress['conversations_processed'] > 0:
            conversations_per_second = progress['conversations_processed'] / (timing['elapsed_time_seconds'] or 1)
            remaining_conversations = progress['total_conversations'] - progress['conversations_processed']
            estimated_seconds = remaining_conversations / conversations_per_second if conversations_per_second > 0 else 0
            
            print(f"📈 Performance:")
            print(f"   Conversations per second: {conversations_per_second:.2f}")
            print(f"   Remaining conversations: {remaining_conversations:,}")
            print(f"   Estimated time remaining: {estimated_seconds/60:.1f} minutes")
        
    else:
        print("❌ No file currently being processed")
        print()
        
        # Check if there are any progress files
        progress_file = Path("./data/enhanced_progress.json")
        if progress_file.exists():
            try:
                with open(progress_file, 'r') as f:
                    data = json.load(f)
                if data.get("current_file"):
                    print("📋 Found saved progress data:")
                    current = data["current_file"]
                    print(f"   File: {current['filepath']}")
                    print(f"   Progress: {current['progress_percentage']:.1f}%")
                    print(f"   Processed: {current['processed_conversations']:,} / {current['total_conversations']:,}")
                    print(f"   Last updated: {current['last_update']}")
            except Exception as e:
                print(f"⚠️  Error reading progress file: {e}")
    
    # Check overall file status
    print("\n📁 Overall File Status:")
    docs_path = Path("./docs")
    if docs_path.exists():
        json_files = list(docs_path.glob("*.json"))
        print(f"   JSON files found: {len(json_files)}")
        
        for json_file in json_files:
            size_mb = json_file.stat().st_size / (1024 * 1024)
            print(f"   - {json_file.name}: {size_mb:.1f} MB")
    
    # Check checkpoint status
    checkpoint_file = Path("./data/processed_files.json")
    if checkpoint_file.exists():
        try:
            with open(checkpoint_file, 'r') as f:
                processed_files = json.load(f)
            print(f"\n✅ Checkpoint status: {len(processed_files)} files processed")
        except Exception as e:
            print(f"\n⚠️  Error reading checkpoint: {e}")
    
    # Check log file
    log_file = Path("./data/embed.log")
    if log_file.exists():
        try:
            with open(log_file, 'r') as f:
                lines = f.readlines()
            print(f"\n📝 Log file: {len(lines)} entries")
            
            # Show last few entries
            print("   Last few log entries:")
            for line in lines[-5:]:
                print(f"   {line.strip()}")
        except Exception as e:
            print(f"\n⚠️  Error reading log file: {e}")


def main():
    """Main entry point"""
    try:
        check_current_progress()
    except Exception as e:
        print(f"❌ Error checking progress: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main() 