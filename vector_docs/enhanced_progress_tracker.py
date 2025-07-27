import json
import logging
import time
from pathlib import Path
from typing import Dict, Set, List, Optional, Generator
from datetime import datetime, timedelta
from dataclasses import dataclass
from langchain.schema import Document

from chatgpt_parser import parse_chatgpt_conversation, get_conversation_stats

logger = logging.getLogger(__name__)

@dataclass
class ProcessingProgress:
    """Track detailed progress for file processing"""
    filepath: str
    total_conversations: int
    processed_conversations: int
    current_batch: int
    total_batches: int
    start_time: datetime
    last_update: datetime
    estimated_time_per_conversation: float = 0.0
    
    @property
    def progress_percentage(self) -> float:
        return (self.processed_conversations / self.total_conversations) * 100 if self.total_conversations > 0 else 0
    
    @property
    def elapsed_time(self) -> timedelta:
        return datetime.now() - self.start_time
    
    @property
    def estimated_remaining_time(self) -> timedelta:
        if self.processed_conversations == 0:
            return timedelta(0)
        
        elapsed_seconds = self.elapsed_time.total_seconds()
        avg_time_per_conversation = elapsed_seconds / self.processed_conversations
        remaining_conversations = self.total_conversations - self.processed_conversations
        estimated_remaining_seconds = remaining_conversations * avg_time_per_conversation
        
        return timedelta(seconds=estimated_remaining_seconds)
    
    def update(self, processed_conversations: int, current_batch: int):
        """Update progress"""
        self.processed_conversations = processed_conversations
        self.current_batch = current_batch
        self.last_update = datetime.now()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "filepath": self.filepath,
            "total_conversations": self.total_conversations,
            "processed_conversations": self.processed_conversations,
            "current_batch": self.current_batch,
            "total_batches": self.total_batches,
            "progress_percentage": self.progress_percentage,
            "start_time": self.start_time.isoformat(),
            "last_update": self.last_update.isoformat(),
            "elapsed_time_seconds": self.elapsed_time.total_seconds(),
            "estimated_remaining_time_seconds": self.estimated_remaining_time.total_seconds(),
            "estimated_completion_time": (datetime.now() + self.estimated_remaining_time).isoformat()
        }


class EnhancedProgressTracker:
    """Enhanced progress tracking for large file processing"""
    
    def __init__(self, progress_file: str = "./data/enhanced_progress.json"):
        self.progress_file = progress_file
        self.current_progress: Optional[ProcessingProgress] = None
        self.load_progress()
    
    def load_progress(self):
        """Load existing progress data"""
        if Path(self.progress_file).exists():
            try:
                with open(self.progress_file, 'r') as f:
                    data = json.load(f)
                    if data.get("current_file"):
                        progress_data = data["current_file"]
                        self.current_progress = ProcessingProgress(
                            filepath=progress_data["filepath"],
                            total_conversations=progress_data["total_conversations"],
                            processed_conversations=progress_data["processed_conversations"],
                            current_batch=progress_data["current_batch"],
                            total_batches=progress_data["total_batches"],
                            start_time=datetime.fromisoformat(progress_data["start_time"]),
                            last_update=datetime.fromisoformat(progress_data["last_update"])
                        )
                        logger.info(f"Loaded existing progress: {self.current_progress.progress_percentage:.1f}% complete")
            except Exception as e:
                logger.error(f"Error loading progress: {e}")
    
    def save_progress(self):
        """Save current progress"""
        data = {
            "current_file": self.current_progress.to_dict() if self.current_progress else None,
            "last_updated": datetime.now().isoformat()
        }
        
        Path(self.progress_file).parent.mkdir(exist_ok=True)
        with open(self.progress_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def start_file_processing(self, filepath: str, batch_size: int = 50):
        """Start tracking progress for a new file"""
        stats = get_conversation_stats(filepath)
        total_conversations = stats.get("total_conversations", 0)
        total_batches = (total_conversations + batch_size - 1) // batch_size
        
        self.current_progress = ProcessingProgress(
            filepath=filepath,
            total_conversations=total_conversations,
            processed_conversations=0,
            current_batch=0,
            total_batches=total_batches,
            start_time=datetime.now(),
            last_update=datetime.now()
        )
        
        logger.info(f"Started processing {filepath}: {total_conversations} conversations in {total_batches} batches")
        self.save_progress()
    
    def update_progress(self, processed_conversations: int, current_batch: int):
        """Update progress for current file"""
        if self.current_progress:
            self.current_progress.update(processed_conversations, current_batch)
            self.save_progress()
            
            # Log progress every 10% or every 50 conversations
            if (processed_conversations % 50 == 0 or 
                processed_conversations % max(1, self.current_progress.total_conversations // 10) == 0):
                self.log_progress()
    
    def log_progress(self):
        """Log current progress with detailed information"""
        if not self.current_progress:
            return
        
        progress = self.current_progress
        elapsed = progress.elapsed_time
        remaining = progress.estimated_remaining_time
        
        # Log to status log file
        status_logger = logging.getLogger("status")
        status_logger.info(f"Progress: {progress.progress_percentage:.1f}% "
                          f"({progress.processed_conversations}/{progress.total_conversations} conversations) "
                          f"Batch: {progress.current_batch}/{progress.total_batches} "
                          f"Elapsed: {elapsed} "
                          f"Remaining: {remaining} "
                          f"ETA: {datetime.now() + remaining}")
        
        # Also log to regular logger
        logger.info(f"Progress: {progress.progress_percentage:.1f}% "
                   f"({progress.processed_conversations}/{progress.total_conversations} conversations) "
                   f"Batch: {progress.current_batch}/{progress.total_batches} "
                   f"Elapsed: {elapsed} "
                   f"Remaining: {remaining} "
                   f"ETA: {datetime.now() + remaining}")
    
    def get_status_report(self) -> Dict:
        """Get detailed status report"""
        if not self.current_progress:
            return {"status": "No file currently being processed"}
        
        progress = self.current_progress
        return {
            "status": "processing",
            "file": progress.filepath,
            "progress": {
                "percentage": progress.progress_percentage,
                "conversations_processed": progress.processed_conversations,
                "total_conversations": progress.total_conversations,
                "current_batch": progress.current_batch,
                "total_batches": progress.total_batches
            },
            "timing": {
                "started_at": progress.start_time.isoformat(),
                "elapsed_time": str(progress.elapsed_time),
                "estimated_remaining": str(progress.estimated_remaining_time),
                "estimated_completion": (datetime.now() + progress.estimated_remaining_time).isoformat()
            }
        }
    
    def complete_file(self):
        """Mark current file as complete"""
        if self.current_progress:
            logger.info(f"Completed processing {self.current_progress.filepath}")
            self.current_progress = None
            self.save_progress()


def enhanced_load_chatgpt_file(filepath: str, batch_size: int = 50, 
                              progress_tracker: EnhancedProgressTracker = None) -> Generator[List[Document], None, None]:
    """
    Enhanced ChatGPT file loader with detailed progress tracking.
    
    Args:
        filepath: Path to the ChatGPT export file
        batch_size: Number of conversations to process per batch
        progress_tracker: Progress tracker instance
    
    Yields:
        Batches of Document objects
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            conversations = data
        elif isinstance(data, dict) and "conversations" in data:
            conversations = data["conversations"]
        else:
            raise ValueError("Unsupported ChatGPT export format")
        
        logger.info(f"Found {len(conversations)} conversations in {filepath}")
        
        # Initialize progress tracking
        if progress_tracker:
            progress_tracker.start_file_processing(filepath, batch_size)
        
        total_processed = 0
        
        # Process conversations in batches
        for i in range(0, len(conversations), batch_size):
            batch = conversations[i:i + batch_size]
            batch_docs = []
            
            for conv in batch:
                docs = parse_chatgpt_conversation(conv, filepath)
                batch_docs.extend(docs)
            
            total_processed += len(batch)
            current_batch = (i // batch_size) + 1
            
            # Update progress
            if progress_tracker:
                progress_tracker.update_progress(total_processed, current_batch)
            
            logger.info(f"Processed batch {current_batch}: {len(batch_docs)} documents "
                       f"(total processed: {total_processed}/{len(conversations)})")
            yield batch_docs
        
        # Mark as complete
        if progress_tracker:
            progress_tracker.complete_file()
            
    except Exception as e:
        logger.error(f"Error loading ChatGPT file {filepath}: {e}")
        yield []


def main():
    """Test the enhanced progress tracker"""
    tracker = EnhancedProgressTracker()
    
    # Example usage
    docs_path = Path("./docs")
    json_files = list(docs_path.glob("*.json"))
    
    if not json_files:
        print("No JSON files found in docs directory")
        return
    
    # Process the largest JSON file
    largest_file = max(json_files, key=lambda f: f.stat().st_size)
    print(f"Processing largest file: {largest_file}")
    
    for batch_docs in enhanced_load_chatgpt_file(str(largest_file), batch_size=50, progress_tracker=tracker):
        # Simulate processing time
        time.sleep(0.1)
        print(f"Processed batch with {len(batch_docs)} documents")
        
        # Show current status
        status = tracker.get_status_report()
        if status.get("status") == "processing":
            progress = status["progress"]
            timing = status["timing"]
            print(f"Progress: {progress['percentage']:.1f}% "
                  f"({progress['conversations_processed']}/{progress['total_conversations']}) "
                  f"ETA: {timing['estimated_completion']}")


if __name__ == "__main__":
    main() 