# Elastic/OpenSearch and Qdrant Ecommerce Demo
This repository contains a demo project that showcases how one can offload their dense vector search to Qdrant while using Elastic/OpenSearch for traditional keyword-based search. This setup is particularly useful for ecommerce applications where both types of search are essential for a comprehensive user experience.

## Elastic startup
You can start a local instance of Elastic by running the following command:
```bash
curl -fsSL https://elastic.co/start-local | sh
```
Subsequent runs can be started with:
```bash
sh elastic-start-lovcal/start.sh
```

## Qdrant startup
To start a local instance of Qdrant, you can use Docker. Run the following command:
```bash
docker run -p 6333:6333 -p 6334:6334 \
    -v "$(pwd)/qdrant_storage:/qdrant/storage:z" \
    qdrant/qdrant
```

