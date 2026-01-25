from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import search_router, health_router
from config.settings import settings

app = FastAPI(
    title="E-commerce Search API",
    description="Hybrid search API using Elasticsearch with dense and sparse embeddings",
    version="1.0.0"
)

# CORS of-cors :D
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(search_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )