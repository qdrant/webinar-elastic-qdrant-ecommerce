from typing import Literal

from fastapi import APIRouter, HTTPException

from models.schemas import SearchRequest, SearchResponse, SearchResult
from services.embedding import embedding_service
from services.elasticsearch import es_service
from services.qdrant import qdrant_service
from utils import reciprocal_rank_fusion

router = APIRouter(tags=["search"])

SEARCH_TYPES = Literal["elasticsearch", "joint"]

@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest, search_type: SEARCH_TYPES = "elasticsearch"):
    """
    Search endpoint that embeds the query and searches Elasticsearch using hybrid search.

    - **query**: The search query text
    - **top_k**: Number of results to return (1-100)
    """
    dense_embedding, sparse_embedding = embedding_service.get_embeddings(request.query)
    if search_type == "elasticsearch":
        results = es_service.search(
            dense_vector=dense_embedding,
            sparse_vector=sparse_embedding,
            top_k=request.top_k
        )
        results = results['hits']['hits']
        results_mapped = [SearchResult(
            id=result['_id'],
            score=result['_score'],
            product_code=result['_source'].get('product_code'),
            prod_name=result['_source'].get('prod_name'),
            product_group_name=result['_source'].get('product_group_name'),
            colour_group_name=result['_source'].get('colour_group_name'),
            department_name=result['_source'].get('department_name'),
            section_name=result['_source'].get('section_name'),
            garment_group_name=result['_source'].get('garment_group_name'),
            detail_desc=result['_source'].get('detail_desc')
        ) for result in results]

        return SearchResponse(results=results_mapped, total=len(results_mapped))
    
    elif search_type == "joint":
        es_results = es_service.search(
            sparse_vector=sparse_embedding,
            top_k=request.top_k
        )
        qdrant_results = qdrant_service.search(
            dense_vector=dense_embedding,
            top_k=request.top_k
        )
        es_article_ids = [result['_source']['product_code'] for result in es_results['hits']['hits']]
        qdrant_article_ids = [result['_source']['product_code'] for result in qdrant_results['hits']['hits']]
        article_id_order = reciprocal_rank_fusion([es_article_ids, qdrant_article_ids])

        results_ordered = sorted(
            es_results['hits']['hits'] + qdrant_results['hits']['hits'],
            key=lambda x: article_id_order.index(x['_source']['product_code']) if x['_source']['product_code'] in article_id_order else len(article_id_order)
        )

        results_mapped = [SearchResult(
            id=result['_id'],
            score=result['_score'],
            product_code=result['_source'].get('product_code'),
            prod_name=result['_source'].get('prod_name'),
            product_group_name=result['_source'].get('product_group_name'),
            colour_group_name=result['_source'].get('colour_group_name'),
            department_name=result['_source'].get('department_name'),
            section_name=result['_source'].get('section_name'),
            garment_group_name=result['_source'].get('garment_group_name'),
            detail_desc=result['_source'].get('detail_desc')
        ) for result in results_ordered]

        return SearchResponse(results=results_mapped, total=len(results_mapped))
    else:
        raise HTTPException(status_code=400, detail=f"Invalid search type: {search_type}. Possible values are: 'elasticsearch', 'joint'")