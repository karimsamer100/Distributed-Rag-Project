import sys
from pathlib import Path

# Add project root to Python path so direct running works
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from rag.retriever import ChromaRetriever
from llm.inference import generate_answer


def test_rag_llm_pipeline():
    """
    Test the full RAG + LLM flow.

    Flow:
    1. User asks a question.
    2. Retriever gets top-k relevant chunks from ChromaDB.
    3. Retrieved chunks are sent to the LLM.
    4. LLM generates the final answer.
    """

    query = "What is load balancing in distributed systems?"

    print("\n[Test] Starting RAG + LLM pipeline test")
    print(f"[Test] Query: {query}")

    print("\n[Test] Retrieving relevant chunks from ChromaDB...")
    retriever = ChromaRetriever(top_k=3)
    retrieved_chunks = retriever.retrieve(query)

    print(f"[Test] Retrieved {len(retrieved_chunks)} chunks.")

    for index, chunk in enumerate(retrieved_chunks, start=1):
        print(f"\nChunk {index}")
        print(f"Title: {chunk['title']}")
        print(f"Similarity Score: {chunk['similarity_score']}")
        print(f"Distance: {chunk['distance']}")
        print(f"Content: {chunk['content']}")

    print("\n[Test] Sending retrieved context to LLM...")
    answer = generate_answer(
        query=query,
        retrieved_chunks=retrieved_chunks,
        mode="rag",
    )

    print("\n[Test] Final Answer:")
    print(answer)

    print("\n[Test] RAG + LLM pipeline test completed.")


if __name__ == "__main__":
    test_rag_llm_pipeline()