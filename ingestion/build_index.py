import sys
from pathlib import Path

# Add project root to Python path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

import chromadb

from ingestion.load_data import load_csv_dataset
from ingestion.chunking import chunk_documents
from ingestion.embedder import TextEmbedder


# Project paths
DATASET_PATH = BASE_DIR / "data" / "raw" / "distributed_systems_dataset.csv"
VECTOR_STORE_DIR = BASE_DIR / "data" / "vector_store"

# ChromaDB settings
CHROMA_COLLECTION_NAME = "distributed_systems_knowledge_base"

# Chunking settings
CHUNK_SIZE = 500
CHUNK_OVERLAP = 80

# Rebuild behavior
RESET_VECTOR_STORE = True


def build_chroma_index():
    """
    Build the ChromaDB vector store from the CSV dataset.

    Steps:
    1. Load CSV documents.
    2. Split documents into chunks.
    3. Generate embeddings for chunks.
    4. Store chunks, embeddings, and metadata inside ChromaDB.
    """
    print("[Ingestion] Loading dataset...")
    documents = load_csv_dataset(DATASET_PATH)
    print(f"[Ingestion] Loaded {len(documents)} documents.")

    print("[Ingestion] Chunking documents...")
    chunks = chunk_documents(
        documents,
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    print(f"[Ingestion] Created {len(chunks)} chunks.")

    print("[Ingestion] Loading embedding model...")
    embedder = TextEmbedder()

    chunk_texts = [chunk["content"] for chunk in chunks]

    print("[Ingestion] Creating embeddings...")
    embeddings = embedder.embed_texts(chunk_texts)

    print("[Ingestion] Connecting to ChromaDB...")
    VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(VECTOR_STORE_DIR))

    if RESET_VECTOR_STORE:
        try:
            client.delete_collection(CHROMA_COLLECTION_NAME)
            print(f"[Ingestion] Deleted old collection: {CHROMA_COLLECTION_NAME}")
        except Exception:
            print("[Ingestion] No old collection found. Creating a new one.")

    collection = client.get_or_create_collection(name=CHROMA_COLLECTION_NAME)

    ids = [chunk["chunk_id"] for chunk in chunks]

    metadatas = [
        {
            "document_id": chunk["document_id"],
            "title": chunk["title"],
            "chunk_index": chunk["chunk_index"],
        }
        for chunk in chunks
    ]

    print("[Ingestion] Adding chunks to ChromaDB...")
    collection.add(
        ids=ids,
        documents=chunk_texts,
        metadatas=metadatas,
        embeddings=embeddings,
    )

    print("[Ingestion] Vector store build completed successfully.")
    print(f"[Ingestion] ChromaDB path: {VECTOR_STORE_DIR}")
    print(f"[Ingestion] Collection name: {CHROMA_COLLECTION_NAME}")
    print(f"[Ingestion] Stored chunks: {collection.count()}")


if __name__ == "__main__":
    build_chroma_index()