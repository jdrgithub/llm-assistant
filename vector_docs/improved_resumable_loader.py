import json
import logging
import time
from pathlib import Path
from typing import Dict, Set, List, Optional
from datetime import datetime

from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

from chatgpt_parser import load_chatgpt_file, get_conversation_stats

# Configuration
DOCS_PATH = "./docs"
CHROMA_PATH = "./data/chroma"
CHECKPOINT_FILE = "./data/processed_files.json"
PROGRESS_FILE = "./data/processing_progress.json"
LOG_FILE = "./data/embed.log"

# Configure logging
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ImprovedResumableLoader:
    """Improved resumable loader for processing documents with detailed progress tracking"""
    
    def __init__(self):
        """Initialize the loader with checkpoint and progress tracking"""
        self.processed_files: Set[str] = set()
        self.progress_data: Dict = {}
        self.embeddings = OllamaEmbeddings(model="mistral")
        self.db = Chroma(persist_directory=CHROMA_PATH, 
                         embedding_function=self.embeddings)
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=500, 
                                                      chunk_overlap=100)
        
        # Ensure data directory exists
        Path("./data").mkdir(exist_ok=True)
        
        self.load_checkpoint()
        self.load_progress()
    
    def load_checkpoint(self):
        """Load the list of processed files"""
        if Path(CHECKPOINT_FILE).exists():
            with open(CHECKPOINT_FILE, 'r') as f:
                self.processed_files = set(json.load(f))
            logger.info(f"Loaded checkpoint with {len(self.processed_files)} processed files")
    
    def save_checkpoint(self):
        """Save the list of processed files"""
        with open(CHECKPOINT_FILE, 'w') as f:
            json.dump(sorted(self.processed_files), f, indent=2)
        logger.info(f"Saved checkpoint with {len(self.processed_files)} processed files")
    
    def load_progress(self):
        """Load detailed progress tracking"""
        if Path(PROGRESS_FILE).exists():
            with open(PROGRESS_FILE, 'r') as f:
                self.progress_data = json.load(f)
            logger.info(f"Loaded progress data for {len(self.progress_data)} files")
        else:
            self.progress_data = {}
    
    def save_progress(self):
        """Save detailed progress tracking"""
        with open(PROGRESS_FILE, 'w') as f:
            json.dump(self.progress_data, f, indent=2)
    
    def update_file_progress(self, filepath: str, status: str, details: Dict = None):
        """Update progress for a specific file"""
        self.progress_data[filepath] = {
            "status": status,
            "last_updated": datetime.now().isoformat(),
            "details": details or {}
        }
        self.save_progress()
    
    def get_file_stats(self, filepath: str) -> Dict:
        """Get statistics for a file before processing"""
        try:
            if filepath.endswith('.json'):
                return get_conversation_stats(filepath)
            else:
                # For other file types, just get basic info
                path = Path(filepath)
                return {
                    "file_size": path.stat().st_size,
                    "file_type": path.suffix,
                    "last_modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat()
                }
        except Exception as e:
            return {"error": str(e)}
    
    def process_file(self, filepath: str) -> bool:
        """Process a single file with detailed progress tracking"""
        try:
            logger.info(f"Starting to process: {filepath}")
            self.update_file_progress(filepath, "processing", 
                                   {"started_at": datetime.now().isoformat()})
            
            # Get file statistics
            stats = self.get_file_stats(filepath)
            logger.info(f"File stats: {stats}")
            
            # Load documents based on file type
            docs = []
            if filepath.endswith('.json'):
                # Process ChatGPT conversations in batches
                total_docs = 0
                for batch_num, batch_docs in enumerate(load_chatgpt_file(filepath, batch_size=50)):
                    docs.extend(batch_docs)
                    total_docs += len(batch_docs)
                    
                    # Update progress every batch
                    self.update_file_progress(filepath, "processing", {
                        "batches_processed": batch_num + 1,
                        "total_docs_so_far": total_docs
                    })
                    
                    logger.info(f"Processed batch {batch_num + 1}: {len(batch_docs)} docs (total: {total_docs})")
            else:
                # Handle other file types (simplified)
                # You can extend this for other file types
                logger.info(f"Unsupported file type: {filepath}")
                self.update_file_progress(filepath, "skipped", 
                                       {"reason": "unsupported_file_type"})
                return False
            
            if not docs:
                logger.warning(f"No documents extracted from {filepath}")
                self.update_file_progress(filepath, "completed", {"docs_extracted": 0})
                return False
            
            # Split documents
            logger.info(f"Splitting {len(docs)} documents into chunks")
            split_docs = self.splitter.split_documents(docs)
            logger.info(f"Created {len(split_docs)} chunks")
            
            # Add to vector database
            logger.info(f"Adding {len(split_docs)} chunks to vector database")
            start_time = time.time()
            self.db.add_documents(split_docs)
            end_time = time.time()
            
            # Update progress
            self.update_file_progress(filepath, "completed", {
                "docs_extracted": len(docs),
                "chunks_created": len(split_docs),
                "processing_time_seconds": end_time - start_time,
                "completed_at": datetime.now().isoformat()
            })
            
            # Mark as processed
            self.processed_files.add(filepath)
            self.save_checkpoint()
            
            logger.info(f"Successfully processed {filepath}: {len(docs)} docs -> {len(split_docs)} chunks")
            return True
            
        except Exception as e:
            logger.error(f"Error processing {filepath}: {e}")
            self.update_file_progress(filepath, "error", {
                "error": str(e),
                "failed_at": datetime.now().isoformat()
            })
            return False
    
    def process_all_files(self):
        """Process all files in the docs directory"""
        docs_path = Path(DOCS_PATH)
        if not docs_path.exists():
            logger.error(f"Docs directory not found: {docs_path}")
            return
        
        # Find all files to process
        all_files = []
        for file_path in docs_path.rglob("*"):
            if file_path.is_file():
                all_files.append(str(file_path.resolve()))
        
        logger.info(f"Found {len(all_files)} files to process")
        
        # Filter out already processed files
        files_to_process = [f for f in all_files if f not in self.processed_files]
        logger.info(f"Need to process {len(files_to_process)} files")
        
        # Process files
        successful = 0
        failed = 0
        
        for i, filepath in enumerate(files_to_process, 1):
            logger.info(f"Processing file {i}/{len(files_to_process)}: {filepath}")
            
            if self.process_file(filepath):
                successful += 1
            else:
                failed += 1
            
            # Save checkpoint after each file
            self.save_checkpoint()
        
        logger.info(f"Processing complete: {successful} successful, {failed} failed")
    
    def get_status_report(self) -> Dict:
        """Get a comprehensive status report"""
        docs_path = Path(DOCS_PATH)
        all_files = []
        if docs_path.exists():
            for file_path in docs_path.rglob("*"):
                if file_path.is_file():
                    all_files.append(str(file_path.resolve()))
        
        processed_count = len(self.processed_files)
        total_count = len(all_files)
        remaining_count = total_count - processed_count
        
        # Get error files
        error_files = [
            filepath for filepath, data in self.progress_data.items()
            if data.get("status") == "error"
        ]
        
        return {
            "total_files": total_count,
            "processed_files": processed_count,
            "remaining_files": remaining_count,
            "error_files": len(error_files),
            "progress_percentage": (processed_count / total_count * 100) if total_count > 0 else 0,
            "recent_errors": error_files[:5]  # Last 5 errors
        }


def main():
    """Main function to run the improved resumable loader"""
    loader = ImprovedResumableLoader()
    
    # Show current status
    status = loader.get_status_report()
    print(f"\nCurrent Status:")
    print(f"Total files: {status['total_files']}")
    print(f"Processed: {status['processed_files']}")
    print(f"Remaining: {status['remaining_files']}")
    print(f"Errors: {status['error_files']}")
    print(f"Progress: {status['progress_percentage']:.1f}%")
    
    if status['remaining_files'] > 0:
        print(f"\nStarting processing...")
        loader.process_all_files()
        
        # Show final status
        final_status = loader.get_status_report()
        print(f"\nFinal Status:")
        print(f"Total files: {final_status['total_files']}")
        print(f"Processed: {final_status['processed_files']}")
        print(f"Errors: {final_status['error_files']}")
        print(f"Progress: {final_status['progress_percentage']:.1f}%")
    else:
        print(f"\nAll files already processed!")


if __name__ == "__main__":
    main() 