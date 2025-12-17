# E-commerce Search API

FastAPI backend for hybrid search using Elasticsearch with dense (bge-small-en-v1.5) and sparse (Splade-v1) embeddings.

## Project Structure

```
backend/
├── main.py              # FastAPI application entry point
├── config/              # Configuration and settings
│   └── settings.py      # Environment-based configuration
├── models/              # Pydantic schemas
│   └── schemas.py       # Request/response models
├── routes/              # API endpoints
│   └── search.py        # Search and health endpoints
├── services/            # Business logic
│   ├── embedding.py     # FastEmbed service
│   └── elasticsearch.py # Elasticsearch service
└── requirements.txt     # Python dependencies
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create `.env` file:
```bash
cp .env.example .env
```

3. Configure environment variables in `.env`:
```
ES_HOST=http://localhost:9200
ES_API_KEY=your_api_key_here
```

## Running

```bash
python main.py
```

Or with uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### POST /search
Search products using hybrid search (dense + sparse embeddings).

**Request:**
```json
{
  "query": "red dress",
  "top_k": 10
}
```

**Response:**
```json
{
  "results": [
    {
      "id": "12345",
      "score": 0.95,
      "prod_name": "Red Summer Dress",
      "product_code": "ABC123",
      ...
    }
  ],
  "total": 42
}
```

### Example curl query
```bash
curl -X POST "http://localhost:8000/search" -H "Content-Type: application/json" -d '{"query": "red dress", "top_k": 10}' | jq
```