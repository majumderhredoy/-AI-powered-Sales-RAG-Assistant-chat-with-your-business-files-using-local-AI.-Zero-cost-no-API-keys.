import logging
import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel
from typing import Optional

from backend.core.rag_engine import RAGEngine
from backend.core.memory import ConversationMemory
from backend.services.sql_parser import run_analytical_query, is_analytical_query
from backend.services.file_watcher import ingest_file
from backend.core.vector_store import VectorStore
from backend.services.export import export_to_pdf, export_to_docx

# Setup
logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize core components
rag_engine = RAGEngine()
memory = ConversationMemory()
vector_store = VectorStore()

UPLOADS_FOLDER = "data/uploads"


# ─── Request Models ────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str
    session_id: str = "default"
    stream: bool = False


class ClearMemoryRequest(BaseModel):
    session_id: str = "default"


# ─── Health Check ──────────────────────────────────────────────────

@router.get("/health")
async def health_check():
    """Check if the API is running."""
    stats = vector_store.get_stats()
    return {
        "status": "healthy",
        "message": "Sales RAG Assistant is running!",
        "vector_store": stats,
    }


# ─── Query Endpoint ────────────────────────────────────────────────

@router.post("/query")
async def query(request: QueryRequest):
    """
    Main query endpoint.
    Detects if analytical query → runs SQL parser (fast).
    Otherwise → runs RAG engine.
    """
    question = request.question.strip()
    session_id = request.session_id

    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    logger.info(f"Query received — session: {session_id} — question: {question}")

    # Save user message to memory
    memory.add_message(session_id, "user", question)

    # Get conversation history
    history = memory.get_history_for_rag(session_id)

    # Try SQL parser first — always fast!
    if is_analytical_query(question):
        logger.info("Routing to SQL Parser...")
        sql_result = run_analytical_query(question)

        if sql_result["success"]:
            answer = sql_result["message"]
            memory.add_message(session_id, "assistant", answer)
            return {
                "answer": answer,
                "query_type": "analytical",
                "sources": [],
                "session_id": session_id,
            }

    # Fall back to RAG engine
    logger.info("Routing to RAG Engine...")
    result = rag_engine.query(question, history)
    answer = result["answer"]

    # Save assistant response to memory
    memory.add_message(session_id, "assistant", answer)

    return {
        "answer": answer,
        "query_type": "rag",
        "sources": result.get("sources", []),
        "session_id": session_id,
    }


# ─── Streaming Query Endpoint ──────────────────────────────────────

@router.post("/query/stream")
async def query_stream(request: QueryRequest):
    """
    Streaming query endpoint.
    Words appear one by one — feels super fast!
    """
    question = request.question.strip()
    session_id = request.session_id

    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    memory.add_message(session_id, "user", question)
    history = memory.get_history_for_rag(session_id)

    # Check SQL parser first for streaming too
    if is_analytical_query(question):
        logger.info("Stream: Routing to SQL Parser...")
        sql_result = run_analytical_query(question)

        if sql_result["success"]:
            answer = sql_result["message"]
            memory.add_message(session_id, "assistant", answer)

            def generate_sql():
                yield answer

            return StreamingResponse(generate_sql(), media_type="text/plain")

    # Fall back to RAG streaming
    full_answer = []

    def generate():
        for token in rag_engine.query_stream(question, history):
            full_answer.append(token)
            yield token
        complete_answer = "".join(full_answer)
        memory.add_message(session_id, "assistant", complete_answer)

    return StreamingResponse(generate(), media_type="text/plain")


# ─── File Upload Endpoint ──────────────────────────────────────────

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a business file and auto-ingest it into the vector store."""
    allowed_extensions = {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".xls"}
    file_ext = Path(file.filename).suffix.lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Allowed: {allowed_extensions}",
        )

    # Save file to uploads folder
    upload_path = Path(UPLOADS_FOLDER) / file.filename
    with open(upload_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    logger.info(f"File uploaded: {file.filename}")

    # Auto-ingest the file
    success = ingest_file(str(upload_path))

    if success:
        stats = vector_store.get_stats()
        return {
            "success": True,
            "message": f"File '{file.filename}' uploaded and ingested successfully!",
            "file_name": file.filename,
            "total_chunks_in_db": stats["total_chunks"],
        }
    else:
        return {
            "success": False,
            "message": f"File uploaded but ingestion failed for '{file.filename}'",
            "file_name": file.filename,
        }


# ─── Files Management ──────────────────────────────────────────────

@router.get("/files")
async def get_files():
    """Get list of all uploaded and ingested files."""
    uploads = Path(UPLOADS_FOLDER)
    files = []

    for f in uploads.iterdir():
        if f.suffix.lower() in {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".xls"}:
            files.append({
                "file_name": f.name,
                "file_size_kb": round(f.stat().st_size / 1024, 2),
                "file_type": f.suffix.lower(),
            })

    ingested_files = vector_store.get_all_files()

    return {
        "uploaded_files": files,
        "ingested_files": ingested_files,
        "total_chunks": vector_store.get_stats()["total_chunks"],
    }


@router.delete("/files/{file_name}")
async def delete_file(file_name: str):
    """Delete a file and remove it from the vector store."""
    file_path = Path(UPLOADS_FOLDER) / file_name

    # Remove from vector store
    vector_store.delete_file(file_name)

    # Remove physical file
    if file_path.exists():
        file_path.unlink()
        return {"success": True, "message": f"File '{file_name}' deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail=f"File '{file_name}' not found")


# ─── Memory / Chat History ─────────────────────────────────────────

@router.get("/history/{session_id}")
async def get_history(session_id: str):
    """Get conversation history for a session."""
    history = memory.get_history(session_id)
    return {
        "session_id": session_id,
        "messages": history,
        "total_messages": len(history),
    }


@router.post("/history/clear")
async def clear_history(request: ClearMemoryRequest):
    """Clear conversation history for a session."""
    memory.clear_session(request.session_id)
    return {"success": True, "message": f"History cleared for session: {request.session_id}"}


@router.get("/sessions")
async def get_sessions():
    """Get all chat sessions."""
    return {
        "sessions": memory.get_all_sessions(),
        "stats": memory.get_stats(),
    }


# ─── Vector Store Stats ────────────────────────────────────────────

@router.get("/stats")
async def get_stats():
    """Get overall system statistics."""
    return {
        "vector_store": vector_store.get_stats(),
        "memory": memory.get_stats(),
        "files": {
            "uploaded": len(list(Path(UPLOADS_FOLDER).iterdir())),
            "ingested": len(vector_store.get_all_files()),
        },
    }


# ─── Export Endpoints ──────────────────────────────────────────────

@router.get("/export/pdf/{session_id}")
async def export_chat_pdf(session_id: str):
    """Export conversation to PDF."""
    messages = memory.get_history(session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="No conversation history found")

    file_path = export_to_pdf(messages, session_id)
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=f"chat_export_{session_id}.pdf",
    )


@router.get("/export/docx/{session_id}")
async def export_chat_docx(session_id: str):
    """Export conversation to DOCX."""
    messages = memory.get_history(session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="No conversation history found")

    file_path = export_to_docx(messages, session_id)
    return FileResponse(
        path=file_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"chat_export_{session_id}.docx",
    )