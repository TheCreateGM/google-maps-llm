# LLM Maps Integration Backend API

Backend API service for integrating Google Maps with LLM queries.

## Project Structure

```
backend/
├── app/
│   ├── config/          # Configuration and settings
│   ├── models/          # Data models and schemas
│   ├── routes/          # API route handlers
│   ├── services/        # Business logic services
│   ├── dependencies.py  # Dependency injection
│   └── main.py         # FastAPI application setup
├── main.py             # Application entry point
├── requirements.txt    # Python dependencies
├── .env.example       # Environment variables template
└── README.md          # This file
```

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Copy environment configuration:
```bash
cp .env.example .env
```

4. Edit `.env` file with your configuration:
- Set your Google Maps API key
- Adjust other settings as needed

## Running the Application

### Development
```bash
python main.py
```

### Production
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API Documentation

Once running, visit:
- Interactive docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health check: http://localhost:8000/health

## Configuration

All configuration is managed through environment variables. See `.env.example` for available options.

## Logging

The application uses structured logging with configurable levels. Logs include:
- Request/response logging
- Service operation logs
- Error tracking
- Performance metrics