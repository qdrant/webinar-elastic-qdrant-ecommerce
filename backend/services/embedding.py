from typing import List, Dict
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
        embedding = list(self.dense_model.embed([text]))[0]
        return embedding.tolist()

    def get_sparse_embedding(self, text: str) -> Dict[str, float]:
        """
        Generate sparse embedding for a given text.
        """
        sparse_result = list(self.sparse_model.embed([text]))[0]
        return {
            str(idx): float(val)
            for idx, val in zip(sparse_result.indices, sparse_result.values)
        }

    def get_embeddings(self, text: str) -> tuple[List[float], Dict[str, float]]:
        """
        Get both dense and sparse embeddings for a text.
        """
        dense = self.get_dense_embedding(text)
        sparse = self.get_sparse_embedding(text)
        return dense, sparse


embedding_service = EmbeddingService()