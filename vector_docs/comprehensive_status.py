#!/usr/bin/env python3
"""
Comprehensive Status Tracking System

This script provides detailed status information about document processing,
combining both old and new progress tracking systems with ChromaDB analysis.
"""

import json
import logging
import time
from pathlib import Path
from typing import Dict, List, Set, Optional
from datetime import datetime, timedelta
from collections import defaultdict, Counter

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

# Configuration - use absolute paths relative to script location
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent

DOCS_PATH = PROJECT_ROOT / "docs"
CHROMA_PATH = PROJECT_ROOT / "data" / "chroma"
OLD_CHECKPOINT_FILE = PROJECT_ROOT / "data" / "processed_files.json"
ENHANCED_PROGRESS_FILE = PROJECT_ROOT / "data" / "enhanced_progress.json"
STATUS_LOG_FILE = PROJECT_ROOT / "data" / "status.log"

# Configure logging
logging.basicConfig(
    filename=STATUS_LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ComprehensiveStatusTracker:
    """Comprehensive status tracking that combines old and new progress systems"""
    
    def __init__(self):
        """Initialize the status tracker"""
        self.docs_path = Path(DOCS_PATH)
        self.chroma_path = Path(CHROMA_PATH)
        self.old_checkpoint_file = Path(OLD_CHECKPOINT_FILE)
        self.enhanced_progress_file = Path(ENHANCED_PROGRESS_FILE)
        
        # Data storage
        self.processed_files: Set[str] = set()
        self.enhanced_progress: Optional[Dict] = None
        self.chroma_analysis: Optional[Dict] = None
        self.directory_stats: Dict = defaultdict(lambda: {"files": 0, "processed": 0, "pending": 0})
        self.json_records: Dict = {}
        
        # Load existing data
        self.load_old_checkpoint()
        self.load_enhanced_progress()
        self.analyze_directories()
        self.analyze_json_files()
        self.analyze_chromadb()
        
        # Auto-fix checkpoint if needed
        self.auto_fix_checkpoint()
    
    def load_old_checkpoint(self):
        """Load the old checkpoint system data"""
        if self.old_checkpoint_file.exists():
            try:
                with open(self.old_checkpoint_file, 'r') as f:
                    checkpoint_data = json.load(f)
                    if isinstance(checkpoint_data, list):
                        self.processed_files = set(checkpoint_data)
                    else:
                        # Handle different checkpoint formats
                        self.processed_files = set()
                logger.info(f"Loaded old checkpoint with {len(self.processed_files)} processed files")
            except Exception as e:
                logger.error(f"Error loading old checkpoint: {e}")
                self.processed_files = set()
        else:
            logger.info("No old checkpoint file found")
            self.processed_files = set()
    
    def load_enhanced_progress(self):
        """Load the enhanced progress system data"""
        if self.enhanced_progress_file.exists():
            try:
                with open(self.enhanced_progress_file, 'r') as f:
                    self.enhanced_progress = json.load(f)
                logger.info("Loaded enhanced progress data")
            except Exception as e:
                logger.error(f"Error loading enhanced progress: {e}")
    
    def analyze_directories(self):
        """Analyze files by directory"""
        if not self.docs_path.exists():
            return
        
        for file_path in self.docs_path.rglob("*"):
            if file_path.is_file():
                # Get relative path from docs directory
                rel_path = file_path.relative_to(self.docs_path)
                directory = rel_path.parent
                
                # Update directory stats
                self.directory_stats[str(directory)]["files"] += 1
                
                # Check if processed - try both absolute and relative paths
                file_path_str = str(file_path)
                file_path_resolved = str(file_path.resolve())
                
                if file_path_str in self.processed_files or file_path_resolved in self.processed_files:
                    self.directory_stats[str(directory)]["processed"] += 1
                else:
                    self.directory_stats[str(directory)]["pending"] += 1
    
    def analyze_json_files(self):
        """Analyze JSON files for record counts"""
        if not self.docs_path.exists():
            return
        
        for json_file in self.docs_path.rglob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                rel_path = str(json_file.relative_to(self.docs_path))
                json_file_str = str(json_file)
                json_file_resolved = str(json_file.resolve())
                
                # Check if processed using both absolute and relative paths
                is_processed = (json_file_str in self.processed_files or 
                              json_file_resolved in self.processed_files)
                
                if isinstance(data, list):
                    # List of conversations
                    self.json_records[rel_path] = {
                        "type": "conversations",
                        "count": len(data),
                        "processed": is_processed
                    }
                elif isinstance(data, dict):
                    if "conversations" in data:
                        # Traditional ChatGPT format
                        self.json_records[rel_path] = {
                            "type": "conversations",
                            "count": len(data["conversations"]),
                            "processed": is_processed
                        }
                    else:
                        # Single record
                        self.json_records[rel_path] = {
                            "type": "single_record",
                            "count": 1,
                            "processed": is_processed
                        }
            except Exception as e:
                logger.error(f"Error analyzing JSON file {json_file}: {e}")
    
    def analyze_chromadb(self):
        """Analyze ChromaDB content"""
        if not self.chroma_path.exists():
            return
        
        try:
            # Initialize ChromaDB connection
            embeddings = OllamaEmbeddings(model="mistral")
            db = Chroma(persist_directory=str(self.chroma_path), 
                       embedding_function=embeddings)
            
            # Get all documents
            results = db.get()
            
            if results and results.get("documents"):
                documents = results["documents"]
                metadatas = results.get("metadatas", [])
                
                # Analyze by source
                source_counts = Counter()
                chunk_sizes = []
                
                for i, doc in enumerate(documents):
                    metadata = metadatas[i] if i < len(metadatas) else {}
                    source = metadata.get("source", "unknown")
                    
                    # Extract directory from source
                    if source != "unknown":
                        source_path = Path(source)
                        if source_path.exists():
                            try:
                                rel_path = source_path.relative_to(self.docs_path)
                                directory = str(rel_path.parent)
                                source_counts[directory] += 1
                            except ValueError:
                                source_counts["unknown"] += 1
                        else:
                            source_counts["unknown"] += 1
                    else:
                        source_counts["unknown"] += 1
                    
                    # Track chunk sizes
                    chunk_sizes.append(len(doc))
                
                # Calculate size distribution
                small_chunks = sum(1 for size in chunk_sizes if size < 500)
                medium_chunks = sum(1 for size in chunk_sizes if 500 <= size < 1000)
                large_chunks = sum(1 for size in chunk_sizes if size >= 1000)
                
                # Count unique sources properly
                unique_sources = set()
                for metadata in metadatas:
                    if isinstance(metadata, dict):
                        source = metadata.get("source", "unknown")
                        unique_sources.add(source)
                    else:
                        unique_sources.add("unknown")
                
                self.chroma_analysis = {
                    "total_chunks": len(documents),
                    "source_counts": dict(source_counts),
                    "size_distribution": {
                        "small": small_chunks,
                        "medium": medium_chunks,
                        "large": large_chunks
                    },
                    "unique_sources": len(unique_sources),
                    "avg_chunks_per_source": len(documents) / max(1, len(unique_sources))
                }
                
                logger.info(f"Analyzed ChromaDB: {len(documents)} chunks from {len(unique_sources)} sources")
            
        except Exception as e:
            logger.error(f"Error analyzing ChromaDB: {e}")
    
    def get_start_time(self) -> Optional[datetime]:
        """Get the start time from logs or progress data"""
        if self.enhanced_progress and self.enhanced_progress.get("current_file"):
            start_time_str = self.enhanced_progress["current_file"].get("start_time")
            if start_time_str:
                return datetime.fromisoformat(start_time_str)
        
        # Try to get from log file
        if Path(STATUS_LOG_FILE).exists():
            try:
                with open(STATUS_LOG_FILE, 'r') as f:
                    for line in f:
                        if "Starting" in line or "Started" in line:
                            # Extract timestamp from log line
                            timestamp_str = line.split(" - ")[0]
                            return datetime.fromisoformat(timestamp_str.replace(" ", "T"))
            except Exception:
                pass
        
        return None
    
    def get_last_activity(self) -> Optional[str]:
        """Get the last activity from logs"""
        if Path(STATUS_LOG_FILE).exists():
            try:
                with open(STATUS_LOG_FILE, 'r') as f:
                    lines = f.readlines()
                    if lines:
                        last_line = lines[-1].strip()
                        return last_line
            except Exception:
                pass
        return None
    
    def auto_fix_checkpoint(self):
        """Automatically fix checkpoint if database contains data for unprocessed files"""
        if not self.chroma_analysis:
            return
        
        # Get all files in docs directory
        docs_files = set()
        if self.docs_path.exists():
            for file_path in self.docs_path.rglob("*"):
                if file_path.is_file():
                    docs_files.add(str(file_path.resolve()))
        
        # Check for files that exist in docs but not in checkpoint
        missing_from_checkpoint = docs_files - self.processed_files
        
        if missing_from_checkpoint:
            logger.info(f"Found {len(missing_from_checkpoint)} files missing from checkpoint")
            
            # Check if any of these files have data in the database
            files_with_data = []
            for file_path in missing_from_checkpoint:
                if self.file_has_database_data(file_path):
                    files_with_data.append(file_path)
            
            if files_with_data:
                logger.info(f"Found {len(files_with_data)} files with database data but missing from checkpoint")
                self.add_files_to_checkpoint(files_with_data)
    
    def file_has_database_data(self, file_path: str) -> bool:
        """Check if a file has data in the database"""
        if not self.chroma_analysis:
            return False
        
        # Look for the file path in the database sources
        file_path_str = str(Path(file_path))
        for source in self.chroma_analysis.get("source_counts", {}).keys():
            if file_path_str in source or Path(file_path).name in source:
                return True
        
        return False
    
    def add_files_to_checkpoint(self, file_paths: List[str]):
        """Add files to the checkpoint"""
        try:
            # Load current checkpoint
            if self.old_checkpoint_file.exists():
                with open(self.old_checkpoint_file, 'r') as f:
                    checkpoint_data = json.load(f)
                    if isinstance(checkpoint_data, list):
                        processed_files = checkpoint_data
                    else:
                        processed_files = []
            else:
                processed_files = []
            
            # Add missing files
            added_count = 0
            for file_path in file_paths:
                if file_path not in processed_files:
                    processed_files.append(file_path)
                    added_count += 1
                    logger.info(f"Auto-added to checkpoint: {file_path}")
            
            # Save updated checkpoint
            if added_count > 0:
                with open(self.old_checkpoint_file, 'w') as f:
                    json.dump(processed_files, f, indent=2)
                logger.info(f"Auto-updated checkpoint with {added_count} missing files")
                
                # Update our local processed_files set
                self.processed_files = set(processed_files)
                
                # Re-analyze directories with updated data
                self.analyze_directories()
                self.analyze_json_files()
                
        except Exception as e:
            logger.error(f"Error auto-fixing checkpoint: {e}")
    
    def display_status(self):
        """Display comprehensive status information"""
        print("Comprehensive Status Report")
        print("=" * 50)
        
        # Overall summary
        total_files = sum(stats["files"] for stats in self.directory_stats.values())
        total_processed = sum(stats["processed"] for stats in self.directory_stats.values())
        total_pending = sum(stats["pending"] for stats in self.directory_stats.values())
        
        print(f"📁 Files in docs/: {total_files} total")
        print(f"✅ Processed: {total_processed} files")
        print(f"🆕 New: {total_pending} files")
        
        if self.chroma_analysis:
            print(f"📊 Database: {self.chroma_analysis['total_chunks']:,} chunks from {self.chroma_analysis['unique_sources']} sources")
        
        # Start time and runtime
        start_time = self.get_start_time()
        if start_time:
            runtime = datetime.now() - start_time
            print(f"🚀 Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"⏱️ Total runtime: {str(runtime).split('.')[0]}")
        
        # Last activity
        last_activity = self.get_last_activity()
        if last_activity:
            print(f"⏱️ Last activity: {last_activity}")
        
        print()
        
        # Directory breakdown
        print("📂 Directory Status:")
        for directory, stats in sorted(self.directory_stats.items()):
            if stats["files"] > 0:
                status_icon = "✅" if stats["pending"] == 0 else "🔄"
                print(f"   {status_icon} {directory}/: {stats['files']} files")
                print(f"      Processed: {stats['processed']}, Pending: {stats['pending']}")
        
        print()
        
        # JSON record tracking
        if self.json_records:
            print("📊 JSON Records Processed:")
            for file_path, info in self.json_records.items():
                status_icon = "✅" if info["processed"] else "🆕"
                percentage = "100%" if info["processed"] else "0%"
                print(f"   {status_icon} {file_path}: {info['count']}/{info['count']} {info['type']} ({percentage})")
        
        print()
        
        # ChromaDB content analysis
        if self.chroma_analysis:
            print("🗄️ ChromaDB Content Analysis:")
            print(f"   📊 Total chunks: {self.chroma_analysis['total_chunks']:,}")
            
            print("   📁 By source directory:")
            for directory, count in sorted(self.chroma_analysis['source_counts'].items()):
                percentage = (count / self.chroma_analysis['total_chunks']) * 100
                print(f"      {directory}/: {count:,} chunks ({percentage:.1f}%)")
            
            print("   📏 Chunk size distribution:")
            dist = self.chroma_analysis['size_distribution']
            total = self.chroma_analysis['total_chunks']
            print(f"      Small (<500 chars): {dist['small']:,} chunks ({(dist['small']/total)*100:.1f}%)")
            print(f"      Medium (500-1000 chars): {dist['medium']:,} chunks ({(dist['medium']/total)*100:.1f}%)")
            print(f"      Large (>1000 chars): {dist['large']:,} chunks ({(dist['large']/total)*100:.1f}%)")
            
            print("   🏷️ Metadata breakdown:")
            print(f"      Source files: {self.chroma_analysis['unique_sources']} unique files")
            print(f"      Average chunks per file: {self.chroma_analysis['avg_chunks_per_source']:.0f}")
        
        print()
        
        # Timeline (simulated from available data)
        print("📅 Recent Activity Timeline:")
        if start_time:
            print(f"[{start_time.strftime('%Y-%m-%d %H:%M:%S')}] 🚀 Starting ingestion of {total_files} files")
        
        # Show some key milestones
        if self.chroma_analysis:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 📊 Database contains {self.chroma_analysis['total_chunks']:,} chunks")
        
        if self.json_records:
            total_json_records = sum(info["count"] for info in self.json_records.values())
            processed_json_records = sum(info["count"] for info in self.json_records.values() if info["processed"])
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 📊 JSON records: {processed_json_records}/{total_json_records} processed")


def main():
    """Main entry point"""
    try:
        tracker = ComprehensiveStatusTracker()
        tracker.display_status()
    except Exception as e:
        print(f"❌ Error generating status report: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main() 