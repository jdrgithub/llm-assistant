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
├── vector_docs/         # Improved document processing system
│   ├── diagnose_progress.py      # Check current processing state
│   ├── chatgpt_parser.py         # Parse ChatGPT conversations
│   ├── improved_resumable_loader.py  # Main processing engine
│   ├── recover_and_resume.py     # Recovery and resume tool
│   └── README_IMPROVED_INGESTION.md  # Detailed usage guide
├── job_tracker/         # Job application tracking system
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

---

## Tech Stack Overview

| Component     | Description |
|---------------|-------------|
| **Ollama**    | Runs a quantized local LLM (like `mistral`) on your CPU or GPU. No cloud needed. |
| **LangChain** | Connects your local LLM, document retriever, and embeddings into a chat-like interface |
| **ChromaDB**  | A lightweight, local vector database that stores chunked embeddings of your documents |
| **RecursiveCharacterTextSplitter** | Breaks long files into 500-token overlapping chunks to improve retrieval accuracy |
| **ChatOllama**| LangChain wrapper that lets you use Ollama models in your app |
| **OllamaEmbeddings** | Embeds your documents and queries for vector search using the same model you use for answering |

---

## How It Works (End to End)

1. **You add files to `docs/`**
   - Supported formats: `.txt`, `.md`, `.pdf`, and ChatGPT exports (both formats)
   - Files can have or lack extensions

2. **You run the improved ingestion system**
   ```bash
   # Check current state first
   python vector_docs/diagnose_progress.py
   
   # Recover from any previous attempts
   python vector_docs/recover_and_resume.py
   
   # Process all files with resumable loading
   python vector_docs/improved_resumable_loader.py
   ```
   - Loads all files with detailed progress tracking
   - Processes large files in batches to avoid memory issues
   - Can resume from where it left off if interrupted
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
# Then index them with the improved system:
python vector_docs/improved_resumable_loader.py

# Now chat with your assistant:
python vector_docs/chat.py
```

---

## Key Features

### Resumable Processing
- **Checkpoint tracking**: Knows which files have been processed
- **Progress saving**: Can resume from where it left off if interrupted
- **Error recovery**: Automatically retries failed files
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
1. Run `python vector_docs/diagnose_progress.py` to see current state
2. Run `python vector_docs/recover_and_resume.py` to resume processing
3. The system will automatically skip already processed files

### For large ChatGPT exports
- The system processes conversations in batches of 50
- Progress is saved after each file
- Check the log file `data/embed.log` for detailed information

---

## Notes

- All embeddings and responses are computed locally
- No internet connection is required after installation
- This is a simple RAG system — not a full memory agent (yet)
- The improved system handles large files much better than the original

---

## Future Ideas

- Add TODO tracking and persistent memory
- Add support for audio (Whisper) or speech (TTS)
- Serve via web UI (e.g., Chainlit)
- Make it agent-like (tools + function calling)

---

MIT Licensed. Built by [you] for local-first AI productivity.
