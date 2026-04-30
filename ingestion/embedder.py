from sentence_transformers import SentenceTransformer


class TextEmbedder:
    """
    Loads the local embedding model and converts text into vectors.
    """

    def __init__(self, model_name="sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def embed_texts(self, texts):
        """
        Convert a list of texts into a list of embeddings.
        """
        if not texts:
            return []

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            show_progress_bar=True,
        )

        return embeddings.tolist()

    def embed_query(self, query):
        """
        Convert one user query into one embedding.
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        embedding = self.model.encode(
            query,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        return embedding.tolist()