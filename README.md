# Local AI Personal Assistant

This project is a local-first AI personal assistant powered by a local LLM (via [Ollama](https://ollama.com)), vector search (via [ChromaDB](https://www.trychroma.com/)), and retrieval-augmented generation (RAG) using [LangChain](https://www.langchain.com/).

You can ask natural language questions about your notes, documents, or exported ChatGPT conversations — all without sending your data to the cloud.

---

## Project Structure

```
llm-assistant/
├── .venv/               # Python virtual environment (not committed)
├── data/                # Vector store files (ChromaDB)
├── docs/                # Your personal text, pdf, or ChatGPT files
├── vector_docs/         # Core document processing system
│   ├── chatgpt_parser.py              # Parse ChatGPT conversations
│   ├── enhanced_progress_tracker.py    # Progress tracking for large files
│   ├── enhanced_resumable_loader.py    # Main processing engine
│   ├── comprehensive_status.py         # Comprehensive status tracking
│   ├── fix_checkpoint.py              # Fix missing files in checkpoint
│   ├── check_current_progress.py       # Status checking utility
│   └── chat.py                         # Query interface
├── job_tracker/         # Job application tracking system
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

---

## Core Modules

| Module | Purpose |
|--------|---------|
| **`chatgpt_parser.py`** | Parse ChatGPT export files into structured documents |
| **`enhanced_progress_tracker.py`** | Track detailed progress for large file processing |
| **`enhanced_resumable_loader.py`** | Main document processing engine with resumable loading |
| **`comprehensive_status.py`** | Comprehensive status tracking and ChromaDB analysis |
| **`fix_checkpoint.py`** | Fix missing files in checkpoint when processing was interrupted |
| **`check_current_progress.py`** | Check current processing status and ETA |
| **`chat.py`** | Query your processed documents |

---

## How It Works (End to End)

1. **You add files to `docs/`**
   - Supported formats: `.txt`, `.md`, `.pdf`, and ChatGPT exports (both formats)
   - Files can have or lack extensions

2. **You run the enhanced ingestion system**
   ```bash
   # Check comprehensive status first
   python vector_docs/comprehensive_status.py
   
   # Process all files with enhanced progress tracking
   python vector_docs/enhanced_resumable_loader.py
   ```
   - Loads all files with detailed progress tracking
   - Processes large files in batches to avoid memory issues
   - Can resume from where it left off if interrupted
   - Shows real-time progress and ETA for large files
   - Saves vectors to `data/chroma/`
   - Maintains detailed status logs in `data/status.log`

3. **You run** `python vector_docs/chat.py`
   - Loads the vector store
   - Accepts natural language questions
   - Finds relevant chunks
   - Uses the local LLM to synthesize an answer

---

## Setup Instructions

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/llm-assistant.git
cd llm-assistant

# Set up Python environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Ollama and pull a model
curl -fsSL https://ollama.com/install.sh | sh
ollama pull mistral  # or llama3, gemma, etc.

# Add your files to the docs/ folder
# Then index them with the enhanced system:
python vector_docs/enhanced_resumable_loader.py

# Now chat with your assistant:
python vector_docs/chat.py
```

---

## Key Features

### Comprehensive Status Tracking
- **Directory-by-directory breakdown**: Shows processed vs pending files by directory
- **JSON record tracking**: Counts conversations and records processed
- **ChromaDB content analysis**: Shows actual database content by source and chunk size
- **Timeline tracking**: Start time, runtime, and periodic status updates
- **Combined progress systems**: Reads both old and new progress data
- **Automatic checkpoint fixing**: Detects and fixes missing checkpoint entries when database contains processed data
- **Detailed status logs**: Complete activity history in `data/status.log`

### Memory Efficient
- **Batch processing**: Handles large ChatGPT exports in small batches
- **Streaming**: Doesn't load entire files into memory at once
- **Chunking**: Splits long conversations into manageable pieces

### ChatGPT Support
- **Multiple formats**: Supports both new and old ChatGPT export formats
- **Conversation structure**: Preserves message order and metadata
- **Individual messages**: Creates documents for each message and full conversations

---

## Example Questions to Try

```text
What AWS services are mentioned in my notes?
Do any files contain lyrics?
Summarize my notes on Terraform.
List all TODOs mentioned across my documents.
What did I write about DNS failover in Route 53?
```

---

## Troubleshooting

### If processing was interrupted
1. Run `python vector_docs/comprehensive_status.py` to see detailed current state (automatically fixes checkpoint issues)
2. Run `python vector_docs/enhanced_resumable_loader.py` to resume processing
3. The system will automatically skip already processed files

### For large ChatGPT exports
- The system processes conversations in batches of 50
- Progress is saved after each batch
- Check the log files `data/embed.log` and `data/status.log` for detailed information
- Use `comprehensive_status.py` for complete status overview

---

## Notes

- All embeddings and responses are computed locally
- No internet connection is required after installation
- The system combines old and new progress tracking for complete status visibility
- Comprehensive status tracking provides detailed ChromaDB content analysis
- Status logs are maintained in `data/status.log` for complete activity history

---

MIT Licensed. Built by [you] for local-first AI productivity.
