from typing import List, Dict, Any

from elasticsearch import Elasticsearch

from config.settings import settings
from .base import BaseSearchService


class ElasticsearchService(BaseSearchService):
    """
    Service for interacting with Elasticsearch.
    """

    def __init__(self):
        self.client = Elasticsearch(
            settings.es_host,
            api_key=settings.es_api_key
        )

    def hybrid_search(
        self,
        dense_vector: List[float],
        sparse_vector: Dict[str, float],
        top_k: int = 10
    ) -> Dict[str, Any]:
        """
        Perform hybrid search combining dense and sparse vectors.
        """
        query = {
            "size": top_k,
            "query": {
                "bool": {
                    "should": [
                        {
                            "knn": {
                                "field": "dense",
                                "query_vector": dense_vector,
                                "num_candidates": settings.knn_candidates,
                                "boost": settings.dense_boost
                            }
                        },
                        {
                            "sparse_vector": {
                                "field": "sparse",
                                "query_vector": sparse_vector,
                                "boost": settings.sparse_boost
                            }
                        }
                    ]
                }
            },
            "_source": [
                "product_code",
                "prod_name",
                "product_group_name",
                "colour_group_name",
                "department_name",
                "section_name",
                "garment_group_name",
                "detail_desc"
            ]
        }

        return self.client.search(index=settings.es_index, body=query)

    def health_check(self) -> bool:
        """
        Check if Elasticsearch is reachable.
        """
        return self.client.ping()


# global instance
es_service = ElasticsearchService()