import os

import polars as pl

from qdrant_client import QdrantClient, models
from tqdm import tqdm

QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "your_api_key_here")
BATCH_SIZE = 500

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
# df = df.sample(n=1_000, seed=42)

client = QdrantClient(url=f"http://{QDRANT_HOST}", api_key=QDRANT_API_KEY)

# create collection if not exists
if not client.collection_exists("products"):
    client.create_collection(
        collection_name="products",
        vectors_config={
            "dense": models.VectorParams(
                size=384,
                distance=models.Distance.COSINE
            )
        },  # size and distance are model dependent
    )

dense_embeddings = df['dense_embedding'].to_list()
sparse_indices = df['sparse_indices'].to_list()
sparse_values = df['sparse_values'].to_list()

def generate_points_in_batches(
    batch_size: int = BATCH_SIZE,
):
    for i in range(0, len(df), batch_size):
        batch = df[i:i + batch_size]
        points = [
            models.PointStruct(
                id=idx,
                vector={
                    "dense": dense_embeddings[idx],
                    # "sparse": models.SparseVector(
                    #     indices=sparse_indices[idx],
                    #     values=sparse_values[idx]
                    # )
                },
                payload={
                    "product_code": row.get("product_code"),
                    "prod_name": row.get("prod_name"),
                    "product_group_name": row.get("product_group_name"),
                    "colour_group_name": row.get("colour_group_name"),
                    "department_name": row.get("department_name"),
                    "section_name": row.get("section_name"),
                    "garment_group_name": row.get("garment_group_name"),
                    "detail_desc": row.get("detail_desc"),
                    "image_url": row.get("image_url"),
                }
            )
            for idx, row in enumerate(batch.iter_rows(named=True), start=i)
        ]
        yield points

total_batches = (len(df) + BATCH_SIZE - 1) // BATCH_SIZE
for batch in tqdm(generate_points_in_batches(), total=total_batches, desc="Uploading points"):
    client.upload_points(
        collection_name="products",
        points=batch
    )

# get collection info
collection_info = client.get_collection("products")
print("Collection info:")
print(collection_info)
