import json
import os
from langchain_text_splitters import RecursiveCharacterTextSplitter

def load_raw_data(filepath="data/raw/bigcommerce_docs.json"):
    """Load scraped data from JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def process_documents(raw_data):
    """Convert raw scraped data into documents with metadata."""
    documents = []

    for doc in raw_data:
        # Join all content blocks into single text
        full_text = "\n\n".join(doc["content"])

        documents.append({
            "text": full_text,
            "metadata": {
                "url": doc["url"],
                "title": doc["title"],
                "type": doc["type"]
            }
        })

    return documents

def chunk_documents(documents, chunk_size=500, chunk_overlap=100):
    """Split documents into smaller chunks for better retrieval."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    chunked_docs = []

    for doc in documents:
        chunks = text_splitter.split_text(doc["text"])

        for i, chunk in enumerate(chunks):
            chunked_docs.append({
                "text": chunk,
                "metadata": {
                    **doc["metadata"],
                    "chunk_id": i,
                    "total_chunks": len(chunks)
                }
            })

    return chunked_docs

def save_processed_data(data, filepath="data/processed/chunks.json"):
    """Save processed chunks to JSON file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(data)} chunks to {filepath}")

if __name__ == "__main__":
    print("Loading raw data...")
    raw_data = load_raw_data()
    print(f"Loaded {len(raw_data)} documents")

    print("\nProcessing documents...")
    documents = process_documents(raw_data)

    print("\nChunking documents...")
    chunks = chunk_documents(documents, chunk_size=500, chunk_overlap=100)

    print("\nSaving processed data...")
    save_processed_data(chunks)

    # Summary
    print("\n--- Processing Summary ---")
    print(f"Original documents: {len(raw_data)}")
    print(f"Total chunks created: {len(chunks)}")

    # Show sample chunk
    print("\n--- Sample Chunk ---")
    sample = chunks[0]
    print(f"Title: {sample['metadata']['title']}")
    print(f"Chunk ID: {sample['metadata']['chunk_id']}/{sample['metadata']['total_chunks']}")
    print(f"Text preview: {sample['text'][:200]}...")
