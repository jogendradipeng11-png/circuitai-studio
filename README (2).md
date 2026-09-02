# CircuitAI Studio — complete local starter

A full-stack AI-assisted circuit design workspace:

- React + Vite frontend
- FastAPI backend
- Gemini cloud generation with structured Pydantic JSON
- Local deterministic fallback when no Gemini key is configured
- Arbitrary PCB width/length and layer count
- Schematic-style interactive SVG canvas
- Component inspector and position editing
- Structural validation
- JSON, SVG and BOM CSV export
- ZIP project export

## Windows quick start

### 1. Backend

Open PowerShell:

```powershell
cd C:\Users\HP\Downloads\circuitai-studio\backend
.\run.ps1
```

The API will run at http://127.0.0.1:8000.

Copy `.env.example` to `.env` and set `GEMINI_API_KEY` to enable cloud generation. Without it, the app still runs using the deterministic demo generator.

### 2. Frontend

Open a second PowerShell:

```powershell
cd C:\Users\HP\Downloads\circuitai-studio\frontend
.\run.ps1
```

Open http://127.0.0.1:5173.

## Existing project migration

If you already have `C:\Users\HP\Downloads\circuitai-studio\backend`, back it up first. Replace the backend `app` folder and requirements with the supplied version, then add the frontend folder.

## AI

The backend uses Google's current `google-genai` SDK and Pydantic structured output. The API key is never sent to the browser.

## Safety

This is an engineering assistant, not an automatic certification or fabrication authority. High-voltage requests must receive qualified engineering review for isolation, creepage/clearance, fusing, thermal behavior, touch safety, EMC and applicable standards.
