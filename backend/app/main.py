from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .models import DesignRequest, DesignResponse, Project
from .engine import generate_design, validate_design, export_project

app = FastAPI(title="CircuitAI Studio API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health():
    return {"ok": True, "service": "CircuitAI Studio"}

@app.post("/api/design/generate", response_model=DesignResponse)
def generate(req: DesignRequest):
    if not req.prompt.strip():
        raise HTTPException(400, "Describe the circuit first.")
    p = generate_design(req.prompt)
    return {"project":p, "checks":validate_design(p)}

@app.post("/api/design/validate")
def validate(project: Project):
    return {"checks":validate_design(project)}

@app.post("/api/design/export")
def export(project: Project):
    return export_project(project)
