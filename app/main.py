import os
from pathlib import Path
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import select
from dotenv import load_dotenv

load_dotenv()

from .database import Base, engine, get_db, wait_for_database
from .models import Document, DocumentPage, FinancialMetric
from .schemas import AskRequest, DocumentOut
from .services.document_processor import extract_pdf, extract_metrics
from .services.retrieval import retrieve_pages
from .services.answer_engine import generate_answer

APP_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
if not UPLOAD_DIR.is_absolute():
    UPLOAD_DIR = Path.cwd() / UPLOAD_DIR
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))
ENABLE_OCR = os.getenv("ENABLE_OCR", "false").lower() == "true"

app = FastAPI(title=os.getenv("APP_NAME", "FilingLens"), version="1.0.0")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")

@app.on_event("startup")
def startup():
    wait_for_database()
    Base.metadata.create_all(bind=engine)

@app.get("/", response_class=HTMLResponse)
def home():
    return (APP_DIR / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/health")
def health():
    return {"status": "ok", "service": "FilingLens"}

@app.get("/api/documents", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    return db.scalars(select(Document).order_by(Document.created_at.desc())).all()

@app.post("/api/documents", response_model=DocumentOut)
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = Path(file.filename or "upload.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {MAX_UPLOAD_MB} MB limit.")
    safe_name = f"{os.urandom(8).hex()}_{filename}"
    destination = UPLOAD_DIR / safe_name
    destination.write_bytes(data)

    document = Document(filename=filename, stored_path=str(destination), status="processing")
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        pages = extract_pdf(str(destination), ENABLE_OCR)
        if not pages:
            raise ValueError("No pages were found in the PDF.")
        document.page_count = len(pages)
        for page in pages:
            db.add(DocumentPage(
                document_id=document.id,
                page_number=page["page_number"],
                content=page["content"]
            ))
        for metric in extract_metrics(pages):
            db.add(FinancialMetric(document_id=document.id, **metric))
        document.status = "processed" if any(p["content"] for p in pages) else "processed_no_text"
        db.commit()
        db.refresh(document)
        return document
    except Exception as exc:
        document.status = "failed"
        db.commit()
        raise HTTPException(status_code=422, detail=f"Could not process PDF: {exc}")

@app.delete("/api/documents/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    try:
        Path(document.stored_path).unlink(missing_ok=True)
    except Exception:
        pass
    db.delete(document)
    db.commit()
    return {"deleted": True}

@app.get("/api/documents/{document_id}/metrics")
def document_metrics(document_id: int, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    metrics = db.scalars(
        select(FinancialMetric).where(FinancialMetric.document_id == document_id)
        .order_by(FinancialMetric.metric_name, FinancialMetric.page_number)
    ).all()
    return [{
        "metric_name": m.metric_name,
        "value_text": m.value_text,
        "numeric_value": m.numeric_value,
        "page_number": m.page_number,
        "source_text": m.source_text
    } for m in metrics]

@app.post("/api/ask")
def ask(request: AskRequest, db: Session = Depends(get_db)):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    if request.document_id is not None and not db.get(Document, request.document_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    pages = retrieve_pages(db, request.question, request.document_id, limit=5)
    answer, mode = generate_answer(request.question, pages)
    sources = []
    for page in pages:
        snippet = " ".join((page.content or "").split())
        sources.append({
            "document_id": page.document_id,
            "page_number": page.page_number,
            "snippet": snippet[:1200] + ("..." if len(snippet) > 1200 else "")
        })
    return {"answer": answer, "mode": mode, "sources": sources}
