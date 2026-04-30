import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from rag.retriever import ChromaRetriever
from llm.inference import generate_answer


SIMILARITY_THRESHOLD = 0.45


def chat():
    retriever = ChromaRetriever(top_k=3)

    print("\nRAG + LLM Chat Test")
    print("Type 'exit' to stop.\n")

    while True:
        query = input("You: ").strip()

        if query.lower() in ["exit", "quit", "bye"]:
            print("Chat ended.")
            break

        if not query:
            continue

        retrieved_chunks = retriever.retrieve(query, top_k=3)

        best_score = retrieved_chunks[0]["similarity_score"]

        print(f"\n[Debug] Best similarity score: {best_score}")

        if best_score >= SIMILARITY_THRESHOLD:
            print("[Mode] RAG answer using vector database")
            answer = generate_answer(
                query=query,
                retrieved_chunks=retrieved_chunks,
                mode="rag",
            )
        else:
            print("[Mode] Fallback answer using model general knowledge")
            answer = generate_answer(
                query=query,
                retrieved_chunks=None,
                mode="fallback",
            )

        print("\nAssistant:")
        print(answer)
        print("-" * 70)


if __name__ == "__main__":
    chat()