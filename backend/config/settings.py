import os

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Elasticsearch configuration
    es_host: str = os.getenv("ES_HOST", "http://localhost:9200")
    es_api_key: str | None = os.getenv("ES_API_KEY", None)
    es_username: str = os.getenv("ES_USERNAME", "elastic")
    es_password: str | None = os.getenv("ES_PASSWORD", None)
    es_index: str = "products"
    es_timeout: int = 30
    es_max_retries: int = 3

    # Qdrant configuration
    qdrant_host: str = os.getenv("QDRANT_HOST", "http://localhost:6333")
    qdrant_api_key: str = os.getenv("QDRANT_API_KEY", None)
    qdrant_collection: str = "products"

    # embedding models
    dense_model_name: str = "BAAI/bge-small-en-v1.5"
    sparse_model_name: str = "prithvida/Splade_PP_en_v1"

    # search configuration
    knn_candidates: int = 100
    dense_boost: float = 0.5
    keyword_boost: float = 0.5  # Boost for traditional keyword search

    # api configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    class Config:
        env_file = ".env"


settings = Settings()