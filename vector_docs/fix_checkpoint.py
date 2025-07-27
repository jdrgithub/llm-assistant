#!/usr/bin/env python3
"""
Fix Checkpoint Script

This script adds missing files to the processed_files.json checkpoint
when they were actually processed but not recorded in the checkpoint.
"""

import json
from pathlib import Path

# Configuration
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
CHECKPOINT_FILE = PROJECT_ROOT / "data" / "processed_files.json"

def fix_checkpoint():
    """Add missing files to the checkpoint"""
    
    # Files that were processed but missing from checkpoint
    missing_files = [
        str(PROJECT_ROOT / "docs" / "chatgpt_docs" / "conversations.json")
    ]
    
    # Load existing checkpoint
    if CHECKPOINT_FILE.exists():
        with open(CHECKPOINT_FILE, 'r') as f:
            processed_files = json.load(f)
    else:
        processed_files = []
    
    # Add missing files
    added_count = 0
    for file_path in missing_files:
        if file_path not in processed_files:
            processed_files.append(file_path)
            added_count += 1
            print(f"Added to checkpoint: {file_path}")
    
    # Save updated checkpoint
    if added_count > 0:
        with open(CHECKPOINT_FILE, 'w') as f:
            json.dump(processed_files, f, indent=2)
        print(f"\nUpdated checkpoint with {added_count} missing files")
        print(f"Total processed files: {len(processed_files)}")
    else:
        print("No missing files found")

if __name__ == "__main__":
    fix_checkpoint() 