def build_rag_prompt(query, retrieved_chunks):
    """
    Build a prompt using retrieved context + user query.

    Input:
        query: str
        retrieved_chunks: list of dicts from retriever

    Output:
        final_prompt: str
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if not retrieved_chunks:
        raise ValueError("No retrieved chunks provided.")

    # Build context string
    context_parts = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        title = chunk.get("title", "No Title")
        content = chunk.get("content", "")

        context_parts.append(
            f"[Source {index}]\nTitle: {title}\nContent: {content}"
        )

    context_text = "\n\n".join(context_parts)

    # Final prompt
    prompt = f"""
You are a helpful assistant answering questions about distributed systems.
Use the provided context to answer naturally. Do not list sources unless the user asks for them.context to answer the question.
If the context is not enough, say that you do not have enough information.

Context:
{context_text}

Question:
{query}

Answer:
""".strip()

    return prompt


def build_fallback_prompt(query):
    """
    Build a fallback prompt when retrieval is weak or irrelevant.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    prompt = f"""
You are a helpful assistant.

Answer the following question using your general knowledge.

Question:
{query}

Answer:
""".strip()

    return prompt


if __name__ == "__main__":
    # Simple test

    sample_chunks = [
        {
            "title": "Load Balancing",
            "content": "Load balancing distributes requests across workers.",
        },
        {
            "title": "Round Robin",
            "content": "Round robin assigns requests in circular order.",
        },
    ]

    query = "What is load balancing?"

    prompt = build_rag_prompt(query, sample_chunks)

    print(prompt)