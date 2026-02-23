import logging
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Setup logger
logger = logging.getLogger(__name__)

# Professional chunking settings optimized for speed + accuracy
CHUNK_SIZE = 2000
CHUNK_OVERLAP = 100
MIN_CHUNK_LENGTH = 100  # Ignore chunks smaller than this


def create_text_splitter() -> RecursiveCharacterTextSplitter:
    """
    Create a smart text splitter that respects natural language boundaries.
    It tries to split by paragraph first, then sentence, then word.
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", ". ", "! ", "? ", ", ", " ", ""],
    )


def chunk_document(parsed_doc: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Takes a parsed document and splits it into smart chunks.
    Each chunk keeps metadata about where it came from.
    """
    if not parsed_doc or not parsed_doc.get("text"):
        logger.warning("Empty document passed to chunker")
        return []

    text = parsed_doc["text"]
    splitter = create_text_splitter()

    # Split the text
    raw_chunks = splitter.split_text(text)

    # Filter out tiny useless chunks
    chunks = []
    for i, chunk_text in enumerate(raw_chunks):
        if len(chunk_text.strip()) < MIN_CHUNK_LENGTH:
            continue

        chunk = {
            "chunk_id": f"{parsed_doc['file_name']}__chunk_{i}",
            "text": chunk_text.strip(),
            "metadata": {
                "file_name": parsed_doc["file_name"],
                "file_path": parsed_doc["file_path"],
                "file_type": parsed_doc["file_type"],
                "chunk_index": i,
                "char_count": len(chunk_text),
                "word_count": len(chunk_text.split()),
            },
        }
        chunks.append(chunk)

    logger.info(
        f"Chunked '{parsed_doc['file_name']}' → {len(chunks)} chunks"
    )
    return chunks


def chunk_multiple_documents(
    parsed_docs: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Chunk multiple documents at once.
    Used during bulk ingestion of a folder.
    """
    all_chunks = []
    for doc in parsed_docs:
        chunks = chunk_document(doc)
        all_chunks.extend(chunks)

    logger.info(
        f"Total chunks created from {len(parsed_docs)} documents: {len(all_chunks)}"
    )
    return all_chunks


def get_chunk_stats(chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Returns useful stats about your chunks.
    Great for debugging and monitoring.
    """
    if not chunks:
        return {}

    char_counts = [c["metadata"]["char_count"] for c in chunks]
    word_counts = [c["metadata"]["word_count"] for c in chunks]

    return {
        "total_chunks": len(chunks),
        "avg_chunk_size_chars": round(sum(char_counts) / len(char_counts)),
        "avg_chunk_size_words": round(sum(word_counts) / len(word_counts)),
        "min_chunk_size": min(char_counts),
        "max_chunk_size": max(char_counts),
        "files_processed": len(set(c["metadata"]["file_name"] for c in chunks)),
    }