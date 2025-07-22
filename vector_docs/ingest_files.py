import os
import sys
import json
import logging
from typing import List

from langchain.docstore.document import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings

CHROMA_PATH = "chroma"
LOG_PATH = "data/embed.log"

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

MODEL_NAME = "mistral"

def load_single_file(filepath: str) -> List[Document]:
    logger.info(f"Loading file: {filepath}")
    try:
        if filepath.endswith(".json"):
            with open(filepath, "r", encoding="utf-8") as f:
                content = json.load(f)
            if isinstance(content, list):
                # File is a list of JSON objects (like ChatGPT exports)
                docs = [Document(page_content=json.dumps(item), metadata={"source": filepath}) for item in content]
            elif isinstance(content, dict):
                # File is a single JSON object
                docs = [Document(page_content=json.dumps(content), metadata={"source": filepath})]
            else:
                raise ValueError("Unsupported JSON structure")
        else:
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()
            docs = [Document(page_content=text, metadata={"source": filepath})]

        logger.info(f"Loaded {len(docs)} docs from: {filepath}")
        return docs

    except Exception as e:
        logger.error(f"Failed to load {filepath}: {e}")
        return []

def load_documents(filepaths: List[str]) -> List[Document]:
    all_docs = []
    for path in filepaths:
        logger.info(f"Processing: {path}")
        docs = load_single_file(path)
        logger.info(f"Loaded {len(docs)} docs from: {path}")
        all_docs.extend(docs)
    logger.info(f"TOTAL DOCUMENTS: {len(all_docs)}")
    return all_docs

def main():
    if len(sys.argv) < 2:
        print("Usage: python ingest_files.py <file1> <file2> ...")
        sys.exit(1)

    filepaths = sys.argv[1:]
    documents = load_documents(filepaths)

    if not documents:
        logger.info("No documents loaded. Exiting.")
        return

    embeddings = OllamaEmbeddings(model=MODEL_NAME)
    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)
    logger.info(f"Adding {len(documents)} documents to vector store...")
    db.add_documents(documents)
    logger.info("✅ Finished adding documents.")

if __name__ == "__main__":
    main()
