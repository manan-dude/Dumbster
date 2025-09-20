# AI-Powered Startup Evaluation Platform

An intelligent platform that automates startup due diligence using Google AI technologies including Gemini, Document AI, Cloud Vision, Vertex AI, BigQuery, and Firebase.

## 🚀 Features

- 📄 **Multi-format Document Processing**: Pitch decks (PDF), call transcripts, emails, founder updates
- 🤖 **AI-Powered Analysis**: Advanced NLP using Google Gemini API and Vertex AI
- 📊 **Industry Benchmarking**: Real-time comparison with sector peers using BigQuery
- ⚠️ **Risk Assessment**: Multi-dimensional risk scoring with red flag detection
- 📈 **Investment Recommendations**: Data-driven recommendations with confidence scores
- 🌐 **Interactive Dashboard**: Modern web interface with real-time updates
- 📋 **Export Capabilities**: Professional deal notes and investment reports

## 🏗️ Architecture

The platform follows the data flow shown in our architecture diagram:

1. **Data Ingestion**: Multiple input sources (pitch decks, transcripts, emails, public data)
2. **Processing Layer**: Google Cloud Vision API, Document AI, Gemini API
3. **AI Analysis Engine**: Gemini models, Vertex AI, NLP processing
4. **Dual Analysis Modules**: Benchmarking + Risk Assessment
5. **Secure Storage**: BigQuery Analytics, Firebase Real-time, Cloud Storage
6. **Output Generation**: Investment reports, deal notes, risk assessments

## 🛠️ Technologies Used

- **Google AI & Cloud**: Gemini API, Vertex AI, Document AI, Cloud Vision, BigQuery, Firebase
- **Backend**: Python 3.9+, FastAPI, Pydantic, asyncio
- **Frontend**: React 18, TypeScript, Chart.js, Axios
- **Infrastructure**: Docker, Google Cloud Run, Cloud Build
- **Database**: Firebase Firestore, BigQuery Data Warehouse
- **Security**: OAuth 2.0, JWT tokens, encrypted storage

## 📦 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 16+
- Google Cloud Account with billing enabled
- Docker (optional)

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/ai-startup-evaluator.git
cd ai-startup-evaluator
```

### 2. Backend Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Google Cloud credentials
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm start  # Development server at http://localhost:3000
```

### 4. Run the Application
```bash
# Backend API server
python -m uvicorn src.main:app --reload --port 8000

# Or use Docker
docker-compose up --build
```

## 🌐 API Endpoints

- `POST /api/evaluate` - Upload documents and get startup evaluation
- `GET /api/benchmarks/{industry}` - Get industry benchmarking data
- `GET /api/evaluations/{id}` - Retrieve evaluation results
- `GET /api/health` - Health check endpoint

## 📊 Sample Output

```json
{
  "company_name": "TechStartup AI",
  "recommendation": "BUY",
  "confidence_score": 78,
  "composite_score": 7.2,
  "risk_assessment": {
    "overall_risk_score": 5.8,
    "red_flags": ["High burn rate", "Limited runway"],
    "risk_breakdown": {
      "team_risk": 3.2,
      "market_risk": 6.5,
      "financial_risk": 7.1
    }
  },
  "benchmarking": {
    "revenue_multiple": 12.5,
    "industry_average": 15.2,
    "percentile_ranking": 65
  }
}
```

## 🧪 Testing

```bash
# Run tests
pytest tests/ -v

# Run with coverage
pytest --cov=src tests/

# Frontend tests
cd frontend && npm test
```

## 🚀 Deployment

### Google Cloud Run
```bash
# Build and deploy
gcloud builds submit --tag gcr.io/PROJECT_ID/startup-evaluator
gcloud run deploy --image gcr.io/PROJECT_ID/startup-evaluator --platform managed
```

### Docker
```bash
docker build -t startup-evaluator .
docker run -p 8000:8000 startup-evaluator
```

## 📁 Project Structure

```
ai-startup-evaluator/
├── src/
│   ├── core/                   # Configuration and utilities
│   ├── services/               # Business logic services
│   ├── models/                 # Data models
│   ├── api/                    # FastAPI routes
│   └── utils/                  # Helper functions
├── frontend/                   # React application
├── tests/                      # Test suite
├── data/                       # Sample data
├── docs/                       # Documentation
└── deployment/                 # Deployment configs
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
