import os

import polars as pl
from tqdm import tqdm
from qdrant_client import QdrantClient, models

BATCH_SIZE = 100
QDRANT_HOST = os.getenv("QDRANT_HOST", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", None)
COLLECTION_NAME = "products"

print("Loading dataset from HuggingFace...")
df = pl.read_parquet('hf://datasets/nleroy917/hm_ecommerce_products_filtered/hm_filtered.parquet')
print(f"Loaded {len(df)} products")

client = QdrantClient(url=QDRANT_HOST, api_key=QDRANT_API_KEY)

# delete existing collection if it exists
if client.collection_exists(COLLECTION_NAME):
    print(f"Deleting existing collection '{COLLECTION_NAME}'...")
    client.delete_collection(COLLECTION_NAME)

# create collection with both dense and sparse vectors
print(f"Creating collection '{COLLECTION_NAME}' with dense and sparse vectors...")
client.create_collection(
    collection_name=COLLECTION_NAME,
    vectors_config={
        "dense": models.VectorParams(
            size=384,  # BGE-small dimension
            distance=models.Distance.COSINE,
        ),
    },
    sparse_vectors_config={"sparse": models.SparseVectorParams()},
)

# process and upload in batches
print(f"Uploading {len(df)} products to Qdrant...")
batch = []
total_uploaded = 0

for row in tqdm(df.iter_rows(named=True), total=len(df), desc="Processing"):
    dense_vector = row.get("dense_embedding")
    sparse_indices = row.get("sparse_indices")
    sparse_values = row.get("sparse_values")

    if dense_vector is None or sparse_indices is None:
        continue

    payload = {
        "product_code": row.get("product_code"),
        "prod_name": row.get("prod_name"),
        "product_group_name": row.get("product_group_name"),
        "colour_group_name": row.get("colour_group_name"),
        "department_name": row.get("department_name"),
        "section_name": row.get("section_name"),
        "index_name": row.get("index_name"),
        "garment_group_name": row.get("garment_group_name"),
        "detail_desc": row.get("detail_desc"),
        "image_url": row.get("image_url"),
    }

    point = models.PointStruct(
        id=int(row["article_id"]),
        vector={
            "dense": dense_vector,
            "sparse": models.SparseVector(
                indices=sparse_indices,
                values=sparse_values,
            ),
        },
        payload=payload,
    )
    batch.append(point)

    if len(batch) >= BATCH_SIZE:
        client.upsert(collection_name=COLLECTION_NAME, points=batch)
        total_uploaded += len(batch)
        batch = []

# upload remaining batch
if batch:
    client.upsert(collection_name=COLLECTION_NAME, points=batch)
    total_uploaded += len(batch)

# verify collection
collection_info = client.get_collection(COLLECTION_NAME)
print(f"\nCollection '{COLLECTION_NAME}' created successfully!")
print(f"Total points uploaded: {total_uploaded}")
print(f"Points in collection: {collection_info.points_count}")