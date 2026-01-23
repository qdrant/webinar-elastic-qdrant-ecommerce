#!/bin/bash

# https://github.com/qdrant/migration
docker run --net=host --rm -it registry.cloud.qdrant.io/library/qdrant-migration elasticsearch \
    --elasticsearch.url $ES_HOST \
    --elasticsearch.insecure-skip-verify \
    --elasticsearch.index 'products' \
    --elasticsearch.username $ES_USERNAME \
    --elasticsearch.password $ES_PASSWORD \
    --qdrant.url 'http://localhost:6334' \
    --qdrant.collection 'products' \
    --migration.batch-size 128