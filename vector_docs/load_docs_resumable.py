from langchain_community.document_loaders import TextLoader, PyPDFLoader, UnstructuredHTMLLoader
from langchain_community.vectorstores import Chroma  # updated import
from langchain_community.embeddings import OllamaEmbeddings  # updated import
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from pathlib import Path
import json
import os
import logging
import time

DOCS_PATH = "./docs"
CHROMA_PATH = "./data/chroma"
CHECKPOINT_FILE = "./data/processed_files.json"
LOG_FILE = "./data/embed.log"

# Configure logging to write to file
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

def load_chatgpt_conversations(path):
    """
    Parses ChatGPT's conversations.json format and returns LangChain Documents
    """
    docs = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict) or "conversations" not in data:
            raise ValueError("Invalid ChatGPT export format")

        for conv in data.get("conversations", []):
            title = conv.get("title", "Untitled")
            messages = conv.get("mapping", {})

            for msg_id, msg in messages.items():
                content = msg.get("message", {}).get("content", {})
                text = None

                if content.get("content_type") == "text":
                    parts = content.get("parts", [])
                    if parts:
                        text = "\n".join(parts)

                if text:
                    docs.append(Document(
                        page_content=text,
                        metadata={
                            "source": str(path),
                            "conversation_title": title,
                            "message_id": msg_id
                        }
                    ))
    except Exception as e:
        logger.error(f"Failed to parse ChatGPT file {path}: {e}")
    return docs

def load_generic_json(path):
    """
    Loads a generic JSON file and flattens it to plain text for embedding
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        raw_text = json.dumps(raw, indent=2)
        return [Document(page_content=raw_text, metadata={"source": str(path)})]
    except Exception as e:
        logger.error(f"Failed to load generic JSON file {path}: {e}")
        return []

def load_checkpoint():
    if Path(CHECKPOINT_FILE).exists():
        with open(CHECKPOINT_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_checkpoint(processed):
    with open(CHECKPOINT_FILE, "w") as f:
        json.dump(sorted(processed), f, indent=2)

def load_and_process_files():
    processed_files = load_checkpoint()

    for path in Path(DOCS_PATH).rglob("*"):
        if path.is_dir():
            continue

        filepath = str(path.resolve())
        if filepath in processed_files:
            logger.info(f"Skipping (already processed): {filepath}")
            continue

        suffix = path.suffix.lower()
        docs = []
        try:
            if path.name == "conversations.json":
                docs = load_chatgpt_conversations(path)
            elif suffix in [".txt", ".md", ""]:
                loader = TextLoader(str(path), encoding="utf-8")
                docs = loader.load()
            elif suffix == ".pdf":
                loader = PyPDFLoader(str(path))
                docs = loader.load()
            elif suffix == ".json":
                docs = load_generic_json(path)
            elif suffix in [".html", ".htm"]:
                loader = UnstructuredHTMLLoader(str(path))
                docs = loader.load()
            else:
                logger.info(f"Skipping unsupported file: {filepath}")
                continue
        except Exception as e:
            logger.error(f"Error loading {filepath}: {e}")
            continue

        if not docs:
            continue

        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
        split_docs = splitter.split_documents(docs)
        logger.info(f"Indexed {len(split_docs)} chunks from: {filepath}")

        yield split_docs, filepath

def main():
    processed = load_checkpoint()
    embeddings = OllamaEmbeddings(model="mistral")

    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)

    for chunk_batch, path in load_and_process_files():
        if not chunk_batch:
            logger.warning(f"No chunks to embed for {path}")
            continue

        logger.info(f"\n➡️ Embedding {len(chunk_batch)} chunks from: {path}")
        start = time.time()

        try:
            db.add_documents(chunk_batch)
        except ValueError as e:
            logger.error(f"Embedding failed for {path}: {e}")
            continue

        end = time.time()
        duration = end - start
        logger.info(f"✅ Saved in {duration:.2f} seconds ({duration / len(chunk_batch):.2f} sec per chunk)")

        processed.add(path)
        save_checkpoint(processed)

    logger.info("✅ Done: all documents indexed and saved.")

if __name__ == "__main__":
    main()
