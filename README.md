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
| **`check_current_progress.py`** | Check current processing status and ETA |
| **`chat.py`** | Query your processed documents |

---

## How It Works (End to End)

1. **You add files to `docs/`**
   - Supported formats: `.txt`, `.md`, `.pdf`, and ChatGPT exports (both formats)
   - Files can have or lack extensions

2. **You run the enhanced ingestion system**
   ```bash
   # Check current state first
   python vector_docs/check_current_progress.py
   
   # Process all files with enhanced progress tracking
   python vector_docs/enhanced_resumable_loader.py
   ```
   - Loads all files with detailed progress tracking
   - Processes large files in batches to avoid memory issues
   - Can resume from where it left off if interrupted
   - Shows real-time progress and ETA for large files
   - Saves vectors to `data/chroma/`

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

### Enhanced Progress Tracking
- **Real-time progress**: Shows exact conversation count and percentage
- **ETA estimation**: Calculates time remaining based on current speed
- **Performance metrics**: Shows conversations per second
- **Detailed logging**: Complete audit trail of processing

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
1. Run `python vector_docs/check_current_progress.py` to see current state
2. Run `python vector_docs/enhanced_resumable_loader.py` to resume processing
3. The system will automatically skip already processed files

### For large ChatGPT exports
- The system processes conversations in batches of 50
- Progress is saved after each batch
- Check the log file `data/embed.log` for detailed information
- Use `check_current_progress.py` for real-time status

---

## Notes

- All embeddings and responses are computed locally
- No internet connection is required after installation
- This is a simple RAG system — not a full memory agent (yet)
- The enhanced system handles large files much better than the original

---

## Future Ideas

- Add TODO tracking and persistent memory
- Add support for audio (Whisper) or speech (TTS)
- Serve via web UI (e.g., Chainlit)
- Make it agent-like (tools + function calling)

---

MIT Licensed. Built by [you] for local-first AI productivity.
