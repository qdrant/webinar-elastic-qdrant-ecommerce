from typing import List
from fastembed import TextEmbedding

from config.settings import settings


class EmbeddingService:
    """
    Service for generating dense and sparse embeddings using FastEmbed.
    """

    def __init__(self):
        self.dense_model = TextEmbedding(model_name=settings.dense_model_name)

    def get_dense_embedding(self, text: str) -> List[float]:
        """
        Generate dense embedding for a given text.
        """
        embedding = next(iter(self.dense_model.embed(text)))
        return embedding.tolist()

    def get_embeddings(self, text: str) -> List[float]:
        """
        Get both dense and sparse embeddings for a text.
        """
        dense = self.get_dense_embedding(text)
        return dense


embedding_service = EmbeddingService()