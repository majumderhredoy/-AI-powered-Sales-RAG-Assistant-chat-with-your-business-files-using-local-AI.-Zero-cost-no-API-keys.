@echo off
echo Starting Sales RAG Assistant Backend...
call venv\Scripts\activate
uvicorn backend.main:app --reload --port 8000