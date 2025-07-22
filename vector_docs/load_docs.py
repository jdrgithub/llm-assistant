from langchain.document_loaders import TextLoader, PyPDFLoader
from langchain.vectorstores import Chroma
from langchain.embeddings import OllamaEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from pathlib import Path
import json
import os
import time

DOCS_PATH = "./docs"
CHROMA_PATH = "./data/chroma"
CHECKPOINT_FILE = "./data/processed_files.json"

def load_chatgpt_conversations(path):
    docs = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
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
                        metadata={"source": str(path), "conversation_title": title, "message_id": msg_id}
                    ))
    except Exception as e:
        print(f"Failed to parse {path}: {e}")
    return docs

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
            print(f"Skipping (already processed): {filepath}")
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
            else:
                print(f"Skipping unsupported file: {filepath}")
                continue
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
            continue

        if not docs:
            continue

        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
        split_docs = splitter.split_documents(docs)
        print(f"Indexed {len(split_docs)} chunks from: {filepath}")

        yield split_docs, filepath

def main():
    processed = load_checkpoint()
    embeddings = OllamaEmbeddings(model="mistral")
    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)

    for chunk_batch, path in load_and_process_files():
        print(f"\n➡️ Embedding {len(chunk_batch)} chunks from: {path}")
        start = time.time()
        db.add_documents(chunk_batch)
        db.persist()
        duration = time.time() - start
        print(f"✅ Saved in {duration:.2f}s ({duration / len(chunk_batch):.2f}s per chunk)")

        processed.add(str(Path(path).resolve()))
        save_checkpoint(processed)

    print("✅ Done: all documents indexed and saved.")

if __name__ == "__main__":
    main()

