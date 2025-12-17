from fastapi import APIRouter, HTTPException

from models.schemas import SearchRequest, SearchResponse, SearchResult
from services.embedding import embedding_service
from services.elasticsearch import es_service

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    Search endpoint that embeds the query and searches Elasticsearch using hybrid search.

    - **query**: The search query text
    - **top_k**: Number of results to return (1-100)
    """
    try:
        dense_embedding, sparse_embedding = embedding_service.get_embeddings(request.query)

        # perform hybrid search
        response = es_service.hybrid_search(
            dense_vector=dense_embedding,
            sparse_vector=sparse_embedding,
            top_k=request.top_k
        )

        # format results
        results = [
            SearchResult(
                id=hit["_id"],
                score=hit["_score"],
                **hit["_source"]
            )
            for hit in response["hits"]["hits"]
        ]

        return SearchResponse(
            results=results,
            total=response["hits"]["total"]["value"]
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/health")
async def health_check():
    """
    Health check endpoint to verify Elasticsearch connectivity.
    """
    try:
        es_is_healthy = es_service.health_check()
        qdrant_is_healthy = es_service.health_check()
        if es_is_healthy and qdrant_is_healthy:
            return {"status": "healthy"}
        else:
            raise HTTPException(status_code=503, detail="One or more services are unhealthy")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")
        