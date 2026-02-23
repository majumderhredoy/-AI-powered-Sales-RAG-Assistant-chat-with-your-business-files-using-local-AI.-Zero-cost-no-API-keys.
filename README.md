# 🤖 Sales RAG Assistant

> An AI-powered Sales Intelligence platform that reads your business files and answers questions in plain English — running 100% locally with zero cost and no API keys.

![Python](https://img.shields.io/badge/Python-3.13-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green)
![React](https://img.shields.io/badge/React-18-blue)
![Ollama](https://img.shields.io/badge/Ollama-Mistral_7B-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ✨ Features

- 📄 **Multi-format Support** — PDF, DOCX, Excel, CSV, TXT
- 🧠 **Local AI** — Mistral 7B via Ollama, zero cost, no API key
- ⚡ **Fast Responses** — Streaming answers appear in 2-3 seconds
- 📊 **Sales Dashboard** — Live charts powered by real data
- 💬 **Conversation Memory** — Remembers your last 10 messages
- 🔍 **SQL-Style Queries** — "Total sales by region" in plain English
- 👀 **Auto File Ingestion** — Drop a file, AI learns it instantly
- 📤 **Export to PDF/DOCX** — Download your conversations
- 🔒 **100% Private** — Everything runs on your machine

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **AI Model** | Mistral 7B Q4 via Ollama |
| **Embeddings** | nomic-embed-text (local) |
| **Vector DB** | ChromaDB (persistent) |
| **Backend** | FastAPI + LangChain |
| **Frontend** | React + Vite + Recharts |
| **Export** | ReportLab (PDF) + python-docx |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Ollama installed

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/sales-rag-assistant.git
cd sales-rag-assistant
```

### 2. Pull AI models
```bash
ollama pull mistral
ollama pull nomic-embed-text
```

### 3. Set up Python environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 4. Start the backend
```bash
uvicorn backend.main:app --reload --port 8000
```

### 5. Start the frontend
```bash
cd frontend
npm install
npm run dev
```

### 6. Open your browser
👉 http://localhost:5173

---

## ▶️ How to Run the Project Every Time

### Option 1 — Using Batch Files (Easiest)
Just double click these files in your project folder:
- **`start_backend.bat`** → starts the backend
- **`start_frontend.bat`** → starts the frontend

Then open 👉 http://localhost:5173

---

### Option 2 — Using VS Code Terminal

**Terminal 1 — Start Backend:**
```bash
cd C:\Users\Arena\sales-rag-assistant
venv\Scripts\activate
uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Start Frontend:**
```bash
cd C:\Users\Arena\sales-rag-assistant\frontend
npm run dev
```

Then open 👉 http://localhost:5173

---

### 🛑 How to Stop
Press **Ctrl + C** in each terminal to stop the servers.

---

## 📖 How to Use

1. **Upload Files** — Go to File Manager and upload your sales data
2. **Ask Questions** — Go to AI Chat and ask in plain English
3. **View Analytics** — Check the Dashboard for visual charts
4. **Export** — Download your chat as PDF or DOCX

---

## 💡 Example Questions

- *"What were total sales last quarter?"*
- *"Which region performed best?"*
- *"Show me top 5 products by revenue"*
- *"What is the average deal size?"*
- *"Compare Q1 vs Q2 performance"*

---

## 🏗️ Project Structure
```
sales-rag-assistant/
├── backend/
│   ├── core/           # RAG engine, vector store, memory
│   ├── services/       # Ingestion, chunking, embeddings, export
│   ├── api/            # FastAPI routes
│   └── main.py         # App entry point
├── frontend/
│   └── src/
│       └── components/ # React components
├── data/
│   ├── uploads/        # Your business files
│   └── chroma_db/      # Vector database
├── start_backend.bat   # One-click backend starter
├── start_frontend.bat  # One-click frontend starter
└── requirements.txt
```

---

## 📝 License

MIT License — free to use, modify, and distribute.

---

*Built with ❤️ using Ollama, FastAPI, ChromaDB, and React*