import json
import os
import pickle
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
VECTOR_STORE_PATH = "data/vectorstore"

def load_chunks(filepath="data/processed/chunks.json"):
    """Load processed chunks."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def create_embeddings(chunks, model_name=EMBEDDING_MODEL):
    """Generate embeddings for all chunks."""
    print(f"Loading embedding model: {model_name}")
    model = SentenceTransformer(model_name)

    texts = [chunk["text"] for chunk in chunks]

    print(f"Generating embeddings for {len(texts)} chunks...")
    embeddings = model.encode(texts, show_progress_bar=True)

    return embeddings

def create_faiss_index(embeddings):
    """Create FAISS index from embeddings."""
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings.astype(np.float32))
    return index

def save_vectorstore(index, chunks, path=VECTOR_STORE_PATH):
    """Save FAISS index and chunks metadata."""
    os.makedirs(path, exist_ok=True)

    # Save FAISS index
    faiss.write_index(index, os.path.join(path, "index.faiss"))

    # Save chunks metadata
    with open(os.path.join(path, "chunks.pkl"), 'wb') as f:
        pickle.dump(chunks, f)

    print(f"Vector store saved to {path}")

def load_vectorstore(path=VECTOR_STORE_PATH):
    """Load FAISS index and chunks metadata."""
    index = faiss.read_index(os.path.join(path, "index.faiss"))

    with open(os.path.join(path, "chunks.pkl"), 'rb') as f:
        chunks = pickle.load(f)

    return index, chunks

def search(query, index, chunks, model, top_k=5):
    """Search for relevant chunks."""
    query_embedding = model.encode([query])
    distances, indices = index.search(query_embedding.astype(np.float32), top_k)

    results = []
    for i, idx in enumerate(indices[0]):
        if idx < len(chunks):
            results.append({
                "chunk": chunks[idx],
                "score": float(distances[0][i])
            })

    return results

if __name__ == "__main__":
    # Load chunks
    print("Loading chunks...")
    chunks = load_chunks()
    print(f"Loaded {len(chunks)} chunks")

    # Create embeddings
    embeddings = create_embeddings(chunks)
    print(f"Created embeddings with shape: {embeddings.shape}")

    # Create FAISS index
    print("\nCreating FAISS index...")
    index = create_faiss_index(embeddings)
    print(f"Index created with {index.ntotal} vectors")

    # Save vector store
    print("\nSaving vector store...")
    save_vectorstore(index, chunks)

    # Test search
    print("\n--- Test Search ---")
    model = SentenceTransformer(EMBEDDING_MODEL)
    test_query = "How to integrate Walmart with BigCommerce?"
    results = search(test_query, index, chunks, model, top_k=3)

    print(f"Query: {test_query}\n")
    for i, result in enumerate(results):
        print(f"Result {i+1} (score: {result['score']:.4f}):")
        print(f"  Title: {result['chunk']['metadata']['title']}")
        print(f"  Text: {result['chunk']['text'][:150]}...")
        print()
