import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.services.file_watcher import file_watcher

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("🚀 Starting Sales RAG Assistant...")
    file_watcher.start()
    logger.info("✅ File Watcher started!")
    yield
    # Shutdown
    logger.info("Shutting down...")
    file_watcher.stop()


# Create FastAPI app
app = FastAPI(
    title="Sales RAG Assistant API",
    description="AI-powered Sales Assistant with RAG, Vector Search, and Analytics",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allows React frontend to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routes
app.include_router(router, prefix="/api")


@app.get("/")
async def root():
    return {
        "message": "Sales RAG Assistant API is running!",
        "docs": "http://localhost:8000/docs",
        "version": "1.0.0",
    }