# Improved ChatGPT Conversation Ingestion System

This system provides a robust, resumable way to ingest your ChatGPT conversation exports into a vector database for local AI querying.

## Quick Start

1. **Place your ChatGPT export file in the `docs/` directory**
   - The system supports both formats:
     - List of conversation objects: `[{"title": "...", "mapping": {...}}, ...]`
     - Traditional format: `{"conversations": [...]}`

2. **Check your current situation**
   ```bash
   python vector_docs/diagnose_progress.py
   ```
   This will show you what files exist and estimate processing time.

3. **Recover from any previous attempts**
   ```bash
   python vector_docs/recover_and_resume.py
   ```
   Choose option 2 to recover and resume processing.

4. **Run the improved loader**
   ```bash
   python vector_docs/improved_resumable_loader.py
   ```
   This will process all files with detailed progress tracking.

## Key Features

### Progress Tracking
- **Checkpoint files**: Tracks which files have been processed
- **Detailed progress**: Records processing time, errors, and statistics
- **Resumable**: Can restart from where it left off if interrupted

### Memory Efficient
- **Batch processing**: Processes conversations in small batches (50 at a time)
- **Streaming**: Doesn't load entire file into memory at once
- **Chunking**: Splits long conversations into manageable pieces

### Error Recovery
- **Automatic retry**: Can retry failed files
- **Error logging**: Detailed error information for debugging
- **Status reporting**: Clear view of what succeeded and what failed

## File Structure

```
vector_docs/
├── diagnose_progress.py      # Check current state
├── chatgpt_parser.py         # Parse ChatGPT conversations
├── improved_resumable_loader.py  # Main processing engine
├── recover_and_resume.py     # Recovery and resume tool
└── README_IMPROVED_INGESTION.md  # This file
```

## Configuration

The system uses these default paths:
- **Input files**: `./docs/` directory
- **Vector database**: `./data/chroma/`
- **Checkpoint file**: `./data/processed_files.json`
- **Progress tracking**: `./data/processing_progress.json`
- **Log file**: `./data/embed.log`

## Processing Details

### For ChatGPT Conversations
- Creates individual message documents
- Creates full conversation documents
- Preserves conversation structure and metadata
- Handles both user and assistant messages

### For Other Files
- Currently supports basic text processing
- Can be extended for PDF, HTML, etc.

## Troubleshooting

### If processing was interrupted
1. Run `diagnose_progress.py` to see current state
2. Run `recover_and_resume.py` to resume processing
3. The system will automatically skip already processed files

### If you want to start fresh
1. Run `recover_and_resume.py`
2. Choose option 3 to clear all progress
3. Run the main loader again

### If you have errors
1. Check the log file: `./data/embed.log`
2. Look for specific error messages
3. The system will retry failed files automatically

## Performance Tips

- **Large files**: The system processes in batches, so large files are handled efficiently
- **Memory usage**: Processing is done in small chunks to minimize memory usage
- **Progress saving**: Checkpoints are saved after each file, so interruptions are minimal

## Example Output

```
Current Status:
Total files: 1
Processed: 0
Remaining: 1
Errors: 0
Progress: 0.0%

Starting processing...
Processing file 1/1: /path/to/conversations.json
File stats: {'total_conversations': 150, 'total_messages': 1200}
Processed batch 1: 250 docs (total: 250)
Processed batch 2: 250 docs (total: 500)
...
Successfully processed /path/to/conversations.json: 1500 docs -> 3000 chunks

Final Status:
Total files: 1
Processed: 1
Errors: 0
Progress: 100.0%
``` 