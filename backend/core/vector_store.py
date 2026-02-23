import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings

# Setup logger
logger = logging.getLogger(__name__)

# ChromaDB storage path
CHROMA_DB_PATH = "data/chroma_db"
COLLECTION_NAME = "sales_rag_collection"


class VectorStore:
    """
    Professional ChromaDB Vector Store Manager.
    Handles storing, retrieving, and managing document chunks.
    """

    def __init__(self):
        """Initialize ChromaDB with persistent storage."""
        self.client = chromadb.PersistentClient(
            path=CHROMA_DB_PATH,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},  # Cosine similarity for better results
        )
        logger.info(f"VectorStore initialized — Collection: {COLLECTION_NAME}")
        logger.info(f"Total chunks in DB: {self.collection.count()}")

    def add_chunks(self, chunks: List[Dict[str, Any]], embeddings: List[List[float]]) -> bool:
        """
        Add chunks with their embeddings to ChromaDB.
        """
        if not chunks or not embeddings:
            logger.warning("No chunks or embeddings to add")
            return False

        try:
            ids = [chunk["chunk_id"] for chunk in chunks]
            documents = [chunk["text"] for chunk in chunks]
            metadatas = [chunk["metadata"] for chunk in chunks]

            # Add to ChromaDB
            self.collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )

            logger.info(f"Successfully added {len(chunks)} chunks to vector store")
            return True

        except Exception as e:
            logger.error(f"Error adding chunks to vector store: {e}")
            return False

    def search(
        self,
        query_embedding: List[float],
        n_results: int = 3,
        file_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for most relevant chunks using vector similarity.
        Returns top n_results most relevant chunks.
        """
        try:
            where = {"file_name": file_filter} if file_filter else None

            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
                include=["documents", "metadatas", "distances"],
            )

            # Format results nicely
            formatted = []
            for i in range(len(results["documents"][0])):
                formatted.append({
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "relevance_score": round(1 - results["distances"][0][i], 4),
                })

            logger.info(f"Search returned {len(formatted)} relevant chunks")
            return formatted

        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            return []

    def delete_file(self, file_name: str) -> bool:
        """
        Delete all chunks belonging to a specific file.
        Useful when a file is updated or removed.
        """
        try:
            self.collection.delete(where={"file_name": file_name})
            logger.info(f"Deleted all chunks for file: {file_name}")
            return True
        except Exception as e:
            logger.error(f"Error deleting file chunks: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store.
        """
        try:
            count = self.collection.count()
            return {
                "total_chunks": count,
                "collection_name": COLLECTION_NAME,
                "storage_path": CHROMA_DB_PATH,
                "status": "healthy" if count >= 0 else "error",
            }
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {"status": "error", "error": str(e)}

    def get_all_files(self) -> List[str]:
        """
        Get list of all unique files stored in the vector store.
        """
        try:
            if self.collection.count() == 0:
                return []
            results = self.collection.get(include=["metadatas"])
            files = list(set(m["file_name"] for m in results["metadatas"]))
            return files
        except Exception as e:
            logger.error(f"Error getting file list: {e}")
            return []


# Single instance to reuse across the app (Singleton pattern)
vector_store = VectorStore()