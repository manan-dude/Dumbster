# API Documentation

## Endpoints

### POST /api/v1/evaluate
Upload documents and evaluate startup.

**Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/evaluate" \
  -H "Content-Type: multipart/form-data" \
  -F "files=@pitch_deck.pdf" \
  -F "files=@transcript.txt" \
  -F "company_name=TechStartup AI"
```

**Response:**
```json
{
  "success": true,
  "evaluation_id": "uuid-here",
  "message": "Evaluation completed successfully",
  "data": {
    "recommendation": "BUY",
    "confidence_score": 78,
    "composite_score": 7.2,
    "risk_score": 5.8
  }
}
```

### GET /api/v1/evaluation/{id}
Get evaluation results by ID.

### GET /api/v1/benchmarks/{industry}
Get industry benchmark data.

### GET /api/v1/health
Health check endpoint.
