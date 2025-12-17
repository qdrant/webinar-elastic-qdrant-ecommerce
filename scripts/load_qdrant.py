import polars as pl

from qdrant_client import QdrantClient, models
from tqdm import tqdm

QDRANT_HOST = "localhost"
QDRANT_API_KEY = "your_api_key_here"
BATCH_SIZE = 500

client = QdrantClient(url=f"http://{QDRANT_HOST}:6333", api_key=QDRANT_API_KEY)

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
        sparse_vectors_config={"sparse": models.SparseVectorParams()},
    )

df = pl.read_parquet("../hm_ecommerce_products_enriched.parquet")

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
                    "sparse": models.SparseVector(
                        indices=sparse_indices[idx],
                        values=sparse_values[idx]
                    )
                },
                payload=row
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