import os

import polars as pl

from elasticsearch.helpers import bulk
from elasticsearch import Elasticsearch
    
df = pl.read_parquet('hf://datasets/nleroy917/hm_ecommerce_products/hm_ecommerce_products_enriched.parquet')

BATCH_SIZE = 500
ES_API_KEY = os.getenv("ES_API_KEY", "your_api_key_here")
ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")
INDEX_SCHEMA_ES = {
    "mappings": {
        "properties": {
            "product_code": {"type": "keyword"},
            "prod_name": {"type": "text"},
            "product_group_name": {"type": "keyword"},
            "colour_group_name": {"type": "keyword"},
            "department_name": {"type": "keyword"},
            "section_name": {"type": "keyword"},
            "garment_group_name": {"type": "keyword"},
            "detail_desc": {"type": "text"},
            # dense embedding storage
            "dense": {
                "type": "dense_vector",
                "dims": 384,
                "index": True,
                "index_options": {
                    # dont use quantization!!! ... keep consistent with Qdrant example
                    # ES by default uses int8 quantization
                    "type": "hnsw"
                },
                "similarity": "cosine"
            },
            # sparse embedding storage
            "sparse": {
                "type": "sparse_vector",
            }
        }
    }
}

esclient = Elasticsearch(ES_HOST, api_key=ES_API_KEY)
esclient.indices.create(index="products", body=INDEX_SCHEMA_ES, ignore=400)

def doc_generator():
    for row in df.iter_rows(named=True):
        yield {
            "_index": "products",
            "_id": row["article_id"],
            "product_code": row.get("product_code"),
            "prod_name": row.get("prod_name"),
            "product_group_name": row.get("product_group_name"),
            "colour_group_name": row.get("colour_group_name"),
            "department_name": row.get("department_name"),
            "section_name": row.get("section_name"),
            "garment_group_name": row.get("garment_group_name"),
            "detail_desc": row.get("detail_desc"),
            "dense": row.get("dense_embedding"),
            "sparse": {
                str(idx): val for idx, val in zip(row.get("sparse_indices"), row.get("sparse_values"))
            },
            "_source": {
                "image_url": row.get("image_url"),
            }
        }

success, failed = bulk(
    esclient,
    doc_generator(),
    chunk_size=BATCH_SIZE,
    raise_on_error=True,
)
print(f"Successfully indexed {success} documents, {failed} failed")
