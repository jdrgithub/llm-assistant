from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import Chroma
from pathlib import Path
import json

DATA_DIR = Path("opportunities")
VECTOR_DB_DIR = "job_tracker_index"

embedding_model = OpenAIEmbeddings()  # or HuggingFaceEmbeddings, etc.
docs = []

for file in DATA_DIR.glob("*.json"):
    with open(file, encoding="utf-8") as f:
        data = json.load(f)

    content_lines = [
        f"Company: {data.get('company')}",
        f"Role: {data.get('role')}",
        f"Recruiter: {data.get('recruiter_name')} ({data.get('recruiter_contact')})",
        f"Status: {'active' if data.get('active') else data.get('status', 'inactive')}",
        f"Interest: {data.get('interest_level')}",
        f"Notes: {data.get('notes', '')}",
        f"Next Steps: {data.get('next_steps', '')}",
        "",
        "Interactions:"
    ]

    for entry in data.get("interactions", []):
        content_lines.append(f"- [{entry.get('date')}] {entry.get('type')}: {entry.get('notes', '')}")

    doc_text = "\n".join(content_lines)

    docs.append({
        "page_content": doc_text,
        "metadata": {
            "company": data.get("company"),
            "role": data.get("role"),
            "interest_level": data.get("interest_level"),
            "active": data.get("active", True),
            "filename": str(file.name),
        }
    })

# Ingest into Chroma
vectorstore = Chroma.from_documents(
    documents=[d["page_content"] for d in docs],
    embedding=embedding_model,
    metadatas=[d["metadata"] for d in docs],
    persist_directory=VECTOR_DB_DIR
)

vectorstore.persist()
print(f"Loaded {len(docs)} documents into Chroma")

