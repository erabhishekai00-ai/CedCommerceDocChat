import faiss
import pickle
from sentence_transformers import SentenceTransformer
from euriai import EuriaiClient
from app.config import (
    EURI_API_KEY, MODEL_NAME, TEMPERATURE,
    VECTOR_STORE_PATH, EMBEDDING_MODEL, TOP_K_RESULTS
)

class RAGPipeline:
    def __init__(self, api_key=None):
        self.api_key = api_key or EURI_API_KEY
        self.index = None
        self.chunks = None
        self.embedding_model = None
        self.llm_client = None

    def load(self):
        """Load vector store and models."""
        # Load FAISS index
        self.index = faiss.read_index(f"{VECTOR_STORE_PATH}/index.faiss")

        # Load chunks metadata
        with open(f"{VECTOR_STORE_PATH}/chunks.pkl", 'rb') as f:
            self.chunks = pickle.load(f)

        # Load embedding model
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)

        # Initialize LLM client
        self.llm_client = EuriaiClient(api_key=self.api_key, model=MODEL_NAME)

        return self

    def retrieve(self, query, top_k=TOP_K_RESULTS):
        """Retrieve relevant documents for a query."""
        query_embedding = self.embedding_model.encode([query])
        distances, indices = self.index.search(query_embedding.astype('float32'), top_k)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.chunks):
                results.append({
                    "text": self.chunks[idx]["text"],
                    "metadata": self.chunks[idx]["metadata"],
                    "score": float(distances[0][i])
                })

        return results

    def generate_response(self, query, context_docs):
        """Generate response using LLM with retrieved context."""
        # Build context from retrieved documents
        context = "\n\n---\n\n".join([
            f"Source: {doc['metadata']['title']}\n{doc['text']}"
            for doc in context_docs
        ])

        # Create prompt
        system_prompt = """You are a helpful assistant for CedCommerce BigCommerce integrations.
Answer questions based on the provided documentation context.
If the answer is not in the context, say "I don't have information about that in the documentation."
Be concise and helpful. Include relevant details from the documentation."""

        user_prompt = f"""{system_prompt}

Context from documentation:
{context}

---

User Question: {query}

Answer:"""

        # Generate response
        response = self.llm_client.generate_completion(
            prompt=user_prompt,
            temperature=TEMPERATURE,
            max_tokens=1024
        )

        return response.get("choices", [{}])[0].get("message", {}).get("content", response.get("text", str(response)))

    def query(self, question):
        """Full RAG pipeline: retrieve + generate."""
        # Retrieve relevant documents
        relevant_docs = self.retrieve(question)

        # Generate response
        response = self.generate_response(question, relevant_docs)

        return {
            "answer": response,
            "sources": [
                {
                    "title": doc["metadata"]["title"],
                    "url": doc["metadata"]["url"],
                    "score": doc["score"]
                }
                for doc in relevant_docs
            ]
        }


if __name__ == "__main__":
    # Test the pipeline
    print("Loading RAG pipeline...")
    rag = RAGPipeline().load()

    test_questions = [
        "How do I install Walmart integration for BigCommerce?",
        "What are the key features of Wish BigCommerce integration?",
        "How to sync products with Fruugo?"
    ]

    for question in test_questions:
        print(f"\n{'='*60}")
        print(f"Q: {question}")
        print(f"{'='*60}")

        result = rag.query(question)
        print(f"\nA: {result['answer']}")
        print(f"\nSources:")
        for src in result['sources'][:3]:
            print(f"  - {src['title']}")
