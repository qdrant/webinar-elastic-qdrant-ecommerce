import importlib

from platform import python_version

from fastapi import APIRouter, __version__ as fastapi_version
from elasticsearch import __version__ as es_sdk_version
qdrant_sdk_version = importlib.metadata.version("qdrant-client")

from services.elasticsearch import es_service
from services.qdrant import qdrant_service

router = APIRouter(tags=["health"])

@router.get("/health")
async def health_check():
    """
    Health check endpoint to verify Elasticsearch connectivity.
    """
    es_is_healthy = es_service.health_check()
    qdrant_is_healthy = qdrant_service.health_check()
    return {
        "es_service_status": "healthy" if es_is_healthy else "unhealthy",
        "qdrant_service_status": "healthy" if qdrant_is_healthy else "unhealthy",
        "fastapi_version": fastapi_version,
        "python_version": python_version(),
        "elasticsearch_sdk_version": f"{es_sdk_version[0]}.{es_sdk_version[1]}.{es_sdk_version[2]}",
        "qdrant_sdk_version": qdrant_sdk_version
    }