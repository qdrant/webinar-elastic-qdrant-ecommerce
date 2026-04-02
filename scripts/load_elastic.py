import os

import polars as pl
from tqdm import tqdm

from elasticsearch.helpers import streaming_bulk
from elasticsearch import Elasticsearch

# Configuration
BATCH_SIZE = 500
ES_USERNAME = os.getenv("ES_USERNAME", "elastic")
ES_PASSWORD = os.getenv("ES_PASSWORD", "changeme")
ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")

# Load dataset
print("Loading dataset from HuggingFace...")
df = pl.read_parquet('hf://datasets/nleroy917/hm_ecommerce_products_filtered/hm_filtered.parquet')
print(f"Loaded {len(df)} products")
INDEX_SCHEMA_ES = {
    "mappings": {
        "properties": {
            "product_code": {"type": "keyword"},
            "prod_name": {"type": "text"},
            "product_group_name": {"type": "keyword"},
            "colour_group_name": {"type": "text"},          # text for case-insensitive matching
            "department_name": {"type": "text"},            # text for full-text search
            "section_name": {"type": "text"},               # text for full-text search
            "index_name": {"type": "text"},                 # gender/category: "Menswear", "Ladieswear", etc.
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

# Delete existing index if it exists
if esclient.indices.exists(index="products"):
    print("Deleting existing index 'products'...")
    esclient.indices.delete(index="products")

print("Creating index 'products'...")
esclient.indices.create(index="products", body=INDEX_SCHEMA_ES)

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

# Index documents with progress bar
print(f"Uploading {len(df)} products to Elasticsearch...")
success = 0
failed = 0

for ok, result in tqdm(
    streaming_bulk(esclient, doc_generator(), chunk_size=BATCH_SIZE, raise_on_error=False),
    total=len(df),
    desc="Processing",
):
    if ok:
        success += 1
    else:
        failed += 1

print(f"\nSuccessfully indexed {success} documents, {failed} failed")
