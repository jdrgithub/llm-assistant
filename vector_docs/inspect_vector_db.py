from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings

CHROMA_PATH = "./data/chroma"
MODEL_NAME = "mistral"

embeddings = OllamaEmbeddings(model=MODEL_NAME)
db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)

# Access internal components
collection = db._collection
client = db._client

# Stats from Chroma directly
collection_stats = client.get_collection(name=collection.name)

# Get stored documents
all_docs = db.get()

# Safely get document count
documents = all_docs.get("documents", [])
metadatas = all_docs.get("metadatas", [])
embeds = all_docs.get("embeddings", [])

print("🗂️ Collection name:", collection.name)
print("📄 Number of documents:", len(documents))
print("📑 Number of metadata entries:", len(metadatas))
print("🧠 Number of embeddings:", len(embeds) if embeds else 0)

# Optional: sample metadata keys
if metadatas:
    print("\n📌 Sample metadata fields from first doc:")
    for key, value in metadatas[0].items():
        print(f"  - {key}: {value}")
else:
    print("\n⚠️ No metadata available.")

# Optional: top sources summary
from collections import Counter
sources = [m.get("source") for m in metadatas if "source" in m]
top_sources = Counter(sources).most_common(5)

print("\n📂 Top sources:")
for src, count in top_sources:
    print(f"  - {src}: {count} docs")
