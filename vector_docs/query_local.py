# src/query_local.py

from chromadb import Client
from sentence_transformers import SentenceTransformer
import openai
import os

# --- Config ---
CHROMA_COLLECTION = "your_collection_name"
EMBED_MODEL = "all-MiniLM-L6-v2"  # Must match your ingestion
OPENAI_MODEL = "gpt-4"
TOP_K = 4

# --- Load Embedding Model ---
embedder = SentenceTransformer(EMBED_MODEL)

# --- Load Chroma Collection ---
client = Client()
collection = client.get_collection(name=CHROMA_COLLECTION)

def query_vector_db(question, k=TOP_K):
    embedding = embedder.encode(question).tolist()
    results = collection.query(query_embeddings=[embedding], n_results=k)
    return results["documents"][0]  # List[str]

def ask_openai_with_context(question, chunks):
    context = "\n\n".join(chunks)
    prompt = f"Context:\n{context}\n\nQuestion: {question}"
    
    response = openai.ChatCompletion.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": "You are an expert assistant. Answer based only on the provided context."},
            {"role": "user", "content": prompt}
        ]
    )
    return response["choices"][0]["message"]["content"]

def main():
    import sys
    question = " ".join(sys.argv[1:])
    if not question:
        print("Please provide a question.")
        return

    chunks = query_vector_db(question)
    answer = ask_openai_with_context(question, chunks)
    print("\n=== Answer ===\n")
    print(answer)

if __name__ == "__main__":
    openai.api_key = os.getenv("OPENAI_API_KEY")  # or load from dotenv/config.py
    main()
