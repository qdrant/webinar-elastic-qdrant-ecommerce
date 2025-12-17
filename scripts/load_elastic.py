from elasticsearch.helpers import bulk
from elasticsearch import Elasticsearch
    
BATCH_SIZE = 500
ES_API_KEY = "your_api_key_here"
ES_HOST = "http://localhost:9200"
INDEX_SCHEMA_ES = {
    "mappings": {
        "properties": {
            "features": {"type": "text"},
            "description": {"type": "text"},
            "embedding": {
                "type": "dense_vector",
                "dims": 384,
                "index": True,
                "index_options": {
                    "type": "hnsw"
                },
                "similarity": "cosine"
            }
        }
    }
}

esclient = Elasticsearch(ES_HOST, api_key=ES_API_KEY)
esclient.indices.create(index="products", body=INDEX_SCHEMA_ES, ignore=400)

# placeholder for now
documents = []

def doc_generator():
    for doc in documents:
        yield {
            "_index": "products",
            "_id": doc["_id"],
            "_source": doc["_source"],
        }

success, failed = bulk(
    esclient,
    doc_generator(),
    chunk_size=BATCH_SIZE,
    raise_on_error=False,
)
print(f"Successfully indexed {success} documents, {failed} failed")
