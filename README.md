# CircuitAI Studio

AI-assisted electronics design platform foundation.

## Includes
- React + TypeScript frontend
- FastAPI backend
- Circuit JSON data model
- AI design prompt interface
- Component library foundation
- BOM generation
- Validation foundation
- Exportable project JSON
- Docker Compose
- GitHub-ready structure

## Run
Backend:
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

Docker:
```bash
docker compose up --build
```

This is an independent project, not Cherry Blossom code. AI-generated electronics require engineering review before manufacture.
