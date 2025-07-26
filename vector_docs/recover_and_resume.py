import json
import os
from pathlib import Path
from datetime import datetime
from improved_resumable_loader import ImprovedResumableLoader


def analyze_current_state():
    """Analyze the current state and provide recovery recommendations"""
    print("Analyzing current ingestion state...")
    
    # Check for existing data
    data_dir = Path("./data")
    docs_dir = Path("./docs")
    
    if not docs_dir.exists():
        print("No docs directory found. Please create it and add your files.")
        return False
    
    # Find JSON files
    json_files = list(docs_dir.rglob("*.json"))
    if not json_files:
        print("No JSON files found in docs directory.")
        return False
    
    print(f"Found {len(json_files)} JSON files:")
    for file in json_files:
        size_mb = file.stat().st_size / 1024 / 1024
        print(f"  - {file.name}: {size_mb:.1f} MB")
    
    # Check for existing progress
    loader = ImprovedResumableLoader()
    status = loader.get_status_report()
    
    print(f"\nCurrent Progress:")
    print(f"  - Total files: {status['total_files']}")
    print(f"  - Processed: {status['processed_files']}")
    print(f"  - Remaining: {status['remaining_files']}")
    print(f"  - Errors: {status['error_files']}")
    print(f"  - Progress: {status['progress_percentage']:.1f}%")
    
    if status['error_files'] > 0:
        print(f"\nFound {status['error_files']} files with errors:")
        for filepath in status['recent_errors']:
            print(f"  - {Path(filepath).name}")
    
    return True


def recover_and_resume():
    """Recover from any issues and resume processing"""
    print("\nStarting recovery and resume process...")
    
    # Analyze current state
    if not analyze_current_state():
        return
    
    # Create loader
    loader = ImprovedResumableLoader()
    
    # Check for error files and retry them
    error_files = [
        filepath for filepath, data in loader.progress_data.items()
        if data.get("status") == "error"
    ]
    
    if error_files:
        print(f"\nRetrying {len(error_files)} files with errors...")
        for filepath in error_files:
            print(f"Retrying: {Path(filepath).name}")
            # Remove from processed files to retry
            if filepath in loader.processed_files:
                loader.processed_files.remove(filepath)
            # Reset progress
            loader.update_file_progress(filepath, "pending")
            # Retry processing
            loader.process_file(filepath)
    
    # Process remaining files
    status = loader.get_status_report()
    if status['remaining_files'] > 0:
        print(f"\nProcessing remaining {status['remaining_files']} files...")
        loader.process_all_files()
    
    # Final status
    final_status = loader.get_status_report()
    print(f"\nRecovery complete!")
    print(f"Final status: {final_status['processed_files']}/{final_status['total_files']} files processed")
    print(f"Progress: {final_status['progress_percentage']:.1f}%")


def main():
    """Main recovery function"""
    print("ChatGPT Conversation Ingestion Recovery Tool")
    print("=" * 50)
    
    choice = input("\nChoose an option:\n1. Analyze current state\n2. Recover and resume processing\n3. Start fresh (clear all progress)\n\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        analyze_current_state()
    elif choice == "2":
        recover_and_resume()
    elif choice == "3":
        confirm = input("This will clear all progress. Are you sure? (y/N): ").strip().lower()
        if confirm == 'y':
            # Clear all progress files
            for file in ["./data/processed_files.json", "./data/processing_progress.json"]:
                if Path(file).exists():
                    Path(file).unlink()
                    print(f"Deleted: {file}")
            print("Progress cleared. Run the main loader to start fresh.")
        else:
            print("Cancelled.")
    else:
        print("Invalid choice.")


if __name__ == "__main__":
    main() 