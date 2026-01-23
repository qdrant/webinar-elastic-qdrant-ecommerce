import os

import polars as pl

from elasticsearch.helpers import bulk
from elasticsearch import Elasticsearch
    
df = pl.read_parquet('hf://datasets/nleroy917/hm_ecommerce_products/hm_ecommerce_products_enriched.parquet')
IGNORE_THESE_DEPARTMENTS = [
    'Expressive Lingerie',
    'Shopbasket Lingerie',
    'Casual Lingerie',
    'Functional Lingerie',
    'Clean Lingerie',
    'Mama Lingerie',
    'Kids Girl UW/NW',
    'Kids Boy UW/NW',
    'Young Girl UW/NW',
    'Young Boy UW/NW',
    'Underwear Woven',
    'Underwear Jersey',
    'Underwear Jersey Fancy inactive from s1',
    'UW',
    'Nightwear',  # might want to exclude this too
    'Baby Nightwear',
    'Loungewear',  # optional - could keep this if you want
]
df = df.filter(~pl.col('department_name').is_in(IGNORE_THESE_DEPARTMENTS))

BATCH_SIZE = 500
ES_USERNAME = os.getenv("ES_USERNAME", "elastic")
ES_PASSWORD = os.getenv("ES_PASSWORD", "changeme")
ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")
INDEX_SCHEMA_ES = {
    "mappings": {
        "properties": {
            "product_code": {"type": "keyword"},
            "prod_name": {"type": "text"},
            "product_group_name": {"type": "keyword"},
            "colour_group_name": {"type": "text"},  # text for case-insensitive matching
            "department_name": {"type": "text"},    # text for full-text search
            "section_name": {"type": "text"},       # text for full-text search
            "index_name": {"type": "text"},         # gender/category: "Menswear", "Ladieswear", etc.
            "garment_group_name": {"type": "keyword"},
            "image_url": {"type": "keyword", "index": False},
            "detail_desc": {"type": "text"},
            "dense": {
                "type": "dense_vector",
                "dims": 384,
                "index": True,
                "index_options": {"type": "hnsw"},
                "similarity": "cosine"
            }
        }
    }
}

esclient = Elasticsearch(
    ES_HOST,
    basic_auth=(ES_USERNAME, ES_PASSWORD),
)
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
            "index_name": row.get("index_name"),
            "garment_group_name": row.get("garment_group_name"),
            "detail_desc": row.get("detail_desc"),
            "dense": row.get("dense_embedding"),
            "image_url": row.get("image_url"),
        }

success, failed = bulk(
    esclient,
    doc_generator(),
    chunk_size=BATCH_SIZE,
    raise_on_error=True,
)
print(f"Successfully indexed {success} documents, {failed} failed")
