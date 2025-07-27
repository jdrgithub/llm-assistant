import json
import logging
import time
from pathlib import Path
from typing import Dict, Set, List, Optional
from datetime import datetime

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

from chatgpt_parser import get_conversation_stats
from enhanced_progress_tracker import EnhancedProgressTracker, enhanced_load_chatgpt_file

# Configuration
DOCS_PATH = "./docs"
CHROMA_PATH = "./data/chroma"
CHECKPOINT_FILE = "./data/processed_files.json"
LOG_FILE = "./data/embed.log"

# Configure logging
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Configure status logging
status_logger = logging.getLogger("status")
status_handler = logging.FileHandler("./data/status.log")
status_handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
status_logger.addHandler(status_handler)
status_logger.setLevel(logging.INFO)


class EnhancedResumableLoader:
    """Enhanced resumable loader with detailed progress tracking for large files"""
    
    def __init__(self):
        """Initialize the loader with checkpoint and progress tracking"""
        self.processed_files: Set[str] = set()
        self.progress_tracker = EnhancedProgressTracker()
        self.embeddings = OllamaEmbeddings(model="mistral")
        self.db = Chroma(persist_directory=CHROMA_PATH, 
                         embedding_function=self.embeddings)
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=500, 
                                                      chunk_overlap=100)
        
        # Ensure data directory exists
        Path("./data").mkdir(exist_ok=True)
        
        self.load_checkpoint()
    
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
    
    def _is_text_file(self, filepath: str) -> bool:
        """Determine if a file should be treated as a text file"""
        file_name = Path(filepath).name.lower()
        
        # Standard text file extensions
        text_extensions = {'.txt', '.md', '.text', '.html', '.htm', '.css', '.js', '.json', '.xml', '.csv', '.log', '.ini', '.cfg', '.conf', '.bash', '.sh', '.py', '.java', '.c', '.cpp', '.h', '.hpp', '.cs', '.php', '.rb', '.pl', '.sql', '.yaml', '.yml', '.toml', '.rst', '.adoc', '.tex', '.rtf'}
        
        # Check if file has a standard text extension
        for ext in text_extensions:
            if file_name.endswith(ext):
                return True
        
        # Check if file has no extension (treat as text)
        if '.' not in file_name:
            return True
        
        # Check for files with timestamp extensions (like .txt@2024-06-13_100043)
        # These are typically text files with backup timestamps
        if '@' in file_name and any(file_name.endswith(f'.{ext}@') for ext in ['txt', 'md', 'text', 'html', 'htm']):
            return True
        
        # Check for files that start with common text file patterns
        text_patterns = ['readme', 'license', 'changelog', 'todo', 'notes', 'lyrics', 'song', 'coding', 'tech', 'python', 'resume', 'appt', 'gerd', 'keto', 'fraud', 'troubleshoot', 'lessons', 'quotes', 'setlists', 'movies', 't-shirts']
        for pattern in text_patterns:
            if pattern in file_name:
                return True
        
        # If we can't determine, try to read the first few bytes to check if it's text
        try:
            with open(filepath, 'rb') as f:
                sample = f.read(1024)
                # Check if the sample contains mostly printable ASCII/UTF-8 characters
                try:
                    sample.decode('utf-8')
                    # If it decodes successfully, it's likely text
                    return True
                except UnicodeDecodeError:
                    return False
        except:
            return False
    
    def process_file(self, filepath: str) -> bool:
        """Process a single file with enhanced progress tracking"""
        try:
            logger.info(f"Starting to process: {filepath}")
            status_logger.info(f"Starting to process: {filepath}")
            
            # Get file statistics
            stats = self.get_file_stats(filepath)
            logger.info(f"File stats: {stats}")
            status_logger.info(f"File stats: {stats}")
            
            # Load documents based on file type
            docs = []
            if filepath.endswith('.json'):
                # Process ChatGPT conversations with enhanced progress tracking
                for batch_docs in enhanced_load_chatgpt_file(filepath, batch_size=50, 
                                                           progress_tracker=self.progress_tracker):
                    docs.extend(batch_docs)
                    
                    # Show current progress
                    status = self.progress_tracker.get_status_report()
                    if status.get("status") == "processing":
                        progress = status["progress"]
                        timing = status["timing"]
                        logger.info(f"Progress: {progress['percentage']:.1f}% "
                                  f"({progress['conversations_processed']}/{progress['total_conversations']}) "
                                  f"ETA: {timing['estimated_completion']}")
            elif self._is_text_file(filepath):
                # Process text files (including files with unusual extensions)
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    if content.strip():
                        # Create document from text content
                        from langchain.schema import Document
                        doc = Document(
                            page_content=content,
                            metadata={
                                "source": filepath,
                                "file_type": "text",
                                "filename": Path(filepath).name
                            }
                        )
                        docs.append(doc)
                        logger.info(f"Loaded text file: {Path(filepath).name} ({len(content)} characters)")
                    else:
                        logger.warning(f"Empty text file: {filepath}")
                        return False
                        
                except Exception as e:
                    logger.error(f"Error reading text file {filepath}: {e}")
                    print(f"❌ File read error: {e}")
                    return False
            else:
                # Handle other file types (simplified)
                logger.info(f"Unsupported file type: {filepath}")
                return False
            
            if not docs:
                logger.warning(f"No documents extracted from {filepath}")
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
            
            # Mark as processed
            self.processed_files.add(filepath)
            self.save_checkpoint()
            
            processing_time = end_time - start_time
            file_size_mb = Path(filepath).stat().st_size / (1024 * 1024)
            throughput = file_size_mb / processing_time if processing_time > 0 else 0
            
            completion_msg = f"Successfully processed {Path(filepath).name}: {len(docs)} docs -> {len(split_docs)} chunks (took {processing_time:.2f}s, {throughput:.1f} MB/s)"
            logger.info(completion_msg)
            status_logger.info(completion_msg)
            
            # Print detailed completion info
            print(f"   📊 Created {len(split_docs):,} chunks from {len(docs)} documents")
            print(f"   🗄️  Added to database in {processing_time:.1f}s")
            print(f"   📈 Throughput: {throughput:.1f} MB/s")
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing {filepath}: {e}")
            print(f"❌ Error details: {e}")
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
        status_logger.info(f"Found {len(all_files)} files to process")
        
        # Filter out already processed files
        files_to_process = [f for f in all_files if f not in self.processed_files]
        logger.info(f"Need to process {len(files_to_process)} files")
        status_logger.info(f"Need to process {len(files_to_process)} files")
        
        # Process files
        successful = 0
        failed = 0
        
        print(f"\nProcessing {len(files_to_process)} files...")
        
        for i, filepath in enumerate(files_to_process, 1):
            file_path = Path(filepath)
            file_size = file_path.stat().st_size
            file_size_mb = file_size / (1024 * 1024)
            start_time = time.time()
            
            print(f"\n📁 Processing file {i}/{len(files_to_process)}: {file_path.name}")
            print(f"   📏 Size: {file_size_mb:.1f} MB ({file_size:,} bytes)")
            print(f"   🕐 Started: {datetime.now().strftime('%H:%M:%S')}")
            
            logger.info(f"Processing file {i}/{len(files_to_process)}: {filepath}")
            
            if self.process_file(filepath):
                end_time = time.time()
                processing_time = end_time - start_time
                successful += 1
                print(f"   ✅ Successfully processed: {file_path.name}")
                print(f"   ⏱️  Time: {processing_time:.1f}s ({file_size_mb/processing_time:.1f} MB/s)")
            else:
                end_time = time.time()
                processing_time = end_time - start_time
                failed += 1
                print(f"   ❌ Failed to process: {file_path.name}")
                print(f"   ⏱️  Time: {processing_time:.1f}s")
        
        print(f"\nProcessing complete: {successful} successful, {failed} failed")
        logger.info(f"Processing complete: {successful} successful, {failed} failed")
    
    def get_status_report(self) -> Dict:
        """Get detailed status report including current file progress"""
        # Get basic file status
        docs_path = Path(DOCS_PATH)
        all_files = []
        if docs_path.exists():
            for file_path in docs_path.rglob("*"):
                if file_path.is_file():
                    all_files.append(str(file_path.resolve()))
        
        files_to_process = [f for f in all_files if f not in self.processed_files]
        
        # Get current progress status
        current_progress = self.progress_tracker.get_status_report()
        
        return {
            "overall": {
                "total_files": len(all_files),
                "processed_files": len(self.processed_files),
                "remaining_files": len(files_to_process),
                "progress_percentage": (len(self.processed_files) / len(all_files) * 100) if all_files else 0
            },
            "current_file_progress": current_progress,
            "files_to_process": files_to_process[:10]  # First 10 files
        }


def main():
    """Main entry point"""
    loader = EnhancedResumableLoader()
    
    # Show initial status
    status = loader.get_status_report()
    print("Enhanced Resumable Loader")
    print("=" * 50)
    print(f"Total files: {status['overall']['total_files']}")
    print(f"Processed: {status['overall']['processed_files']}")
    print(f"Remaining: {status['overall']['remaining_files']}")
    print(f"Progress: {status['overall']['progress_percentage']:.1f}%")
    
    # Show current file progress if any
    current_progress = status['current_file_progress']
    if current_progress.get("status") == "processing":
        print(f"\nCurrently processing: {current_progress['file']}")
        progress = current_progress['progress']
        timing = current_progress['timing']
        print(f"File progress: {progress['percentage']:.1f}% "
              f"({progress['conversations_processed']}/{progress['total_conversations']})")
        print(f"Elapsed: {timing['elapsed_time']}")
        print(f"ETA: {timing['estimated_completion']}")
    
    # Start processing
    print("\nStarting processing...")
    loader.process_all_files()


if __name__ == "__main__":
    main() 