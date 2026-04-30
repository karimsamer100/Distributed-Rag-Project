def chunk_text(text, chunk_size=500, chunk_overlap=80):
    """
    Split one long text into smaller overlapping chunks.

    For our current dataset, most paragraphs are already short.
    Still, this function is useful for completeness and future larger data.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative")

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    text = text.strip()

    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start = end - chunk_overlap

    return chunks


def chunk_documents(documents, chunk_size=500, chunk_overlap=80):
    """
    Convert documents into chunks.

    Input:
        documents = [
            {"id": "1", "title": "Load Balancing", "content": "..."}
        ]

    Output:
        chunks = [
            {
                "chunk_id": "1_chunk_0",
                "document_id": "1",
                "title": "Load Balancing",
                "content": "...",
                "chunk_index": 0
            }
        ]
    """
    all_chunks = []

    for document in documents:
        document_id = document["id"]
        title = document["title"]
        content = document["content"]

        text_chunks = chunk_text(
            content,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        for index, text_chunk in enumerate(text_chunks):
            all_chunks.append(
                {
                    "chunk_id": f"{document_id}_chunk_{index}",
                    "document_id": document_id,
                    "title": title,
                    "content": text_chunk,
                    "chunk_index": index,
                }
            )

    return all_chunks