from typing import List, Tuple
from fastembed import TextEmbedding, SparseTextEmbedding

from config.settings import settings


class EmbeddingService:
    """
    Service for generating dense and sparse embeddings using FastEmbed.
    """

    def __init__(self):
        self.dense_model = TextEmbedding(model_name=settings.dense_model_name)
        self.sparse_model = SparseTextEmbedding(model_name=settings.sparse_model_name)

    def get_dense_embedding(self, text: str) -> List[float]:
        """
        Generate dense embedding for a given text.
        """
        embedding = next(iter(self.dense_model.embed(text)))
        return embedding.tolist()

    def get_sparse_embedding(self, text: str) -> Tuple[List[int], List[float]]:
        """
        Generate sparse embedding for a given text using Splade.
        Returns (indices, values) tuple for Qdrant SparseVector.
        """
        embedding = next(iter(self.sparse_model.embed(text)))
        return embedding.indices.tolist(), embedding.values.tolist()

    def get_embeddings(self, text: str) -> Tuple[List[float], Tuple[List[int], List[float]]]:
        """
        Get both dense and sparse embeddings for a text.
        """
        dense = self.get_dense_embedding(text)
        sparse = self.get_sparse_embedding(text)
        return dense, sparse


embedding_service = EmbeddingService()