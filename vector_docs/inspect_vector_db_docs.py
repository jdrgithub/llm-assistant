from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings

CHROMA_PATH = "./data/chroma"

# Reconnect to the DB
db = Chroma(persist_directory=CHROMA_PATH, embedding_function=OllamaEmbeddings(model="mistral"))

# Get list of all stored documents
docs = db.get()['documents']
metas = db.get()['metadatas']

# Preview the first 5 documents and metadata
for i in range(min(5, len(docs))):
    print(f"\n--- Document {i+1} ---")
    print("Content:", docs[i][:200], "..." if len(docs[i]) > 200 else "")
    print("Metadata:", metas[i])
