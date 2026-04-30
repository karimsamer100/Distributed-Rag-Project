import sys
from pathlib import Path

# Add project root to Python path so direct running works
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

import chromadb

from ingestion.embedder import TextEmbedder


# Paths and Chroma settings
VECTOR_STORE_DIR = BASE_DIR / "data" / "vector_store"
CHROMA_COLLECTION_NAME = "distributed_systems_knowledge_base"

# Retrieval settings
DEFAULT_TOP_K = 3


class ChromaRetriever:
    """
    Retrieves the most relevant chunks from ChromaDB for a user query.
    """

    def __init__(self, top_k=DEFAULT_TOP_K):
        self.top_k = top_k

        self.client = chromadb.PersistentClient(path=str(VECTOR_STORE_DIR))

        self.collection = self.client.get_collection(
            name=CHROMA_COLLECTION_NAME
        )

        self.embedder = TextEmbedder()

    def retrieve(self, query, top_k=None):
        """
        Retrieve top-k relevant chunks from ChromaDB.

        Returns:
            A list of dictionaries:
            [
                {
                    "content": "...",
                    "title": "...",
                    "document_id": "...",
                    "similarity_score": 0.82
                }
            ]
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if top_k is None:
            top_k = self.top_k

        query_embedding = self.embedder.embed_query(query)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        retrieved_chunks = []

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        for document, metadata, distance in zip(documents, metadatas, distances):
            # Chroma returns distance, so smaller is better.
            # This converts it into a simple similarity-like score.
            similarity_score = 1 / (1 + distance)

            retrieved_chunks.append(
                {
                    "content": document,
                    "title": metadata.get("title"),
                    "document_id": metadata.get("document_id"),
                    "chunk_index": metadata.get("chunk_index"),
                    "similarity_score": round(similarity_score, 4),
                    "distance": round(distance, 4),
                }
            )

        return retrieved_chunks


if __name__ == "__main__":
    retriever = ChromaRetriever(top_k=3)

    test_query = "What is load balancing in distributed systems?"

    chunks = retriever.retrieve(test_query)

    print(f"\nQuery: {test_query}\n")

    for index, chunk in enumerate(chunks, start=1):
        print(f"Result {index}")
        print(f"Title: {chunk['title']}")
        print(f"Similarity Score: {chunk['similarity_score']}")
        print(f"Distance: {chunk['distance']}")
        print(f"Content: {chunk['content']}")
        print("-" * 60)