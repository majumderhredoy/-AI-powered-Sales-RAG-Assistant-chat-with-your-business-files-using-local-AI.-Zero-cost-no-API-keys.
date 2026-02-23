import logging
import time
import threading
from pathlib import Path
from typing import Set
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from backend.services.ingestion import parse_document
from backend.services.chunker import chunk_document
from backend.services.embeddings import get_embeddings_batch
from backend.core.vector_store import VectorStore

# Setup logger
logger = logging.getLogger(__name__)

UPLOADS_FOLDER = "data/uploads"
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".xls"}

# Track files already processed
processed_files: Set[str] = set()


def ingest_file(file_path: str) -> bool:
    """
    Full pipeline: parse → chunk → embed → store.
    This is called automatically when a new file is detected!
    """
    try:
        path = Path(file_path)

        # Skip unsupported files
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return False

        # Skip already processed files
        if str(path.absolute()) in processed_files:
            logger.info(f"File already processed: {path.name}")
            return False

        logger.info(f"🔄 Auto-ingesting: {path.name}")

        # Step 1: Parse
        doc = parse_document(file_path)
        if not doc:
            logger.error(f"Failed to parse: {path.name}")
            return False

        # Step 2: Chunk
        chunks = chunk_document(doc)
        if not chunks:
            logger.error(f"No chunks created for: {path.name}")
            return False

        # Step 3: Embed
        texts = [c["text"] for c in chunks]
        embeddings = get_embeddings_batch(texts)
        if not embeddings:
            logger.error(f"Failed to generate embeddings for: {path.name}")
            return False

        # Step 4: Store in ChromaDB
        vs = VectorStore()

        # Delete old version if file was updated
        vs.delete_file(path.name)

        # Store new version
        success = vs.add_chunks(chunks, embeddings)

        if success:
            processed_files.add(str(path.absolute()))
            logger.info(f"✅ Successfully ingested: {path.name} — {len(chunks)} chunks")
            return True
        else:
            logger.error(f"Failed to store chunks for: {path.name}")
            return False

    except Exception as e:
        logger.error(f"Error ingesting {file_path}: {e}")
        return False


def ingest_existing_files():
    """
    Ingest files only if they are NOT already in the vector store.
    Skips files that are already embedded — saves huge time on restart!
    """
    uploads = Path(UPLOADS_FOLDER)
    if not uploads.exists():
        uploads.mkdir(parents=True, exist_ok=True)
        return

    vs = VectorStore()
    already_ingested = vs.get_all_files()  # Files already in ChromaDB

    files = [f for f in uploads.iterdir() if f.suffix.lower() in SUPPORTED_EXTENSIONS]
    logger.info(f"Found {len(files)} files — {len(already_ingested)} already ingested")

    for file in files:
        if file.name in already_ingested:
            logger.info(f"⏭️ Skipping (already in DB): {file.name}")
            processed_files.add(str(file.absolute()))
            continue
        ingest_file(str(file))


class FileChangeHandler(FileSystemEventHandler):
    """
    Watches the uploads folder for new or modified files.
    Automatically triggers ingestion when files are added!
    """

    def on_created(self, event):
        """Called when a new file is dropped in the folder."""
        if not event.is_directory:
            file_path = event.src_path
            logger.info(f"📁 New file detected: {Path(file_path).name}")
            # Small delay to ensure file is fully written
            time.sleep(1)
            ingest_file(file_path)

    def on_modified(self, event):
        """Called when an existing file is updated."""
        if not event.is_directory:
            file_path = event.src_path
            path = Path(file_path)
            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                logger.info(f"📝 File updated: {path.name}")
                # Remove from processed set so it gets re-ingested
                processed_files.discard(str(path.absolute()))
                time.sleep(1)
                ingest_file(file_path)


class FileWatcher:
    """
    Manages the file watching service.
    Runs in background thread so it doesn't block the app!
    """

    def __init__(self):
        self.observer = Observer()
        self.is_running = False

    def start(self):
        """Start watching the uploads folder."""
        uploads = Path(UPLOADS_FOLDER)
        uploads.mkdir(parents=True, exist_ok=True)

        # First ingest all existing files
        logger.info("Ingesting existing files on startup...")
        ingest_existing_files()

        # Then start watching for new files
        handler = FileChangeHandler()
        self.observer.schedule(handler, str(uploads), recursive=False)
        self.observer.start()
        self.is_running = True
        logger.info(f"👀 File Watcher started — watching: {UPLOADS_FOLDER}")

    def stop(self):
        """Stop the file watcher."""
        if self.is_running:
            self.observer.stop()
            self.observer.join()
            self.is_running = False
            logger.info("File Watcher stopped")

    def get_status(self):
        """Get watcher status."""
        return {
            "is_running": self.is_running,
            "watching_folder": UPLOADS_FOLDER,
            "processed_files_count": len(processed_files),
            "processed_files": list(processed_files),
        }


# Single instance
file_watcher = FileWatcher()