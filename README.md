# SQL Bot

Production-ready SQL chatbot for SAP P2P data. Ask questions in natural language and get instant answers from your knowledge database.

## Architecture

- **Backend**: FastAPI (Python) with JSON-based data store — no database required
- **Frontend**: React + Vite with Material UI
- **AI**: Azure OpenAI (GPT-4o)
- **Data**: 15 SAP Excel files ingested into JSON for in-memory querying

## Quick Start

### 1. Backend Setup

```bash
cd backend
pip3 install -r requirements.txt
cp .env.example .env
# Edit .env with your Azure OpenAI credentials
python3 main.py
```

The backend will:
- Auto-ingest Excel files from `../excel/` on first run
- Start on `http://localhost:8000`
- Health check: `http://localhost:8000/api/health`

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:5173`

### 3. Environment Variables

Edit `backend/.env`:

```env
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_API_VERSION=2024-08-01-preview
```

## Sample Questions

- "How many purchase orders are there?"
- "List all vendors with their country"
- "Show PO line items for the latest orders"
- "What is the total invoice value by vendor?"
- "Which vendors have open AP items?"
- "Show the change history for PO 4500000123"

## Safety Guardrails

- **Read-only**: Only SELECT queries allowed
- **Blocklist**: INSERT, UPDATE, DELETE, DROP, TRUNCATE, ALTER blocked
- **Row limit**: Max 200 rows per query
- **Query timeout**: 30 seconds default
- **Validation**: All query instructions validated before execution

## Project Structure

```
sqlbot/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py             # Settings from .env
│   ├── ingest.py             # Excel → JSON ingestion
│   ├── data_store.py         # In-memory pandas query engine
│   ├── schema_introspect.py  # SAP table schema & relationships
│   ├── llm_service.py        # Azure OpenAI integration
│   ├── sql_safety.py         # Query validation guardrails
│   ├── routes.py             # API endpoints
│   ├── data/                 # Generated JSON data files
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/       # React UI components
│       ├── services/         # API client
│       └── index.css         # Design tokens
├── excel/                    # Source SAP Excel files
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/sql-chat` | Send chat message, get AI response with data |
| GET | `/api/health` | Health check with table/relationship counts |
| GET | `/api/tables` | List all available tables |
| GET | `/api/schema` | Full schema metadata |
