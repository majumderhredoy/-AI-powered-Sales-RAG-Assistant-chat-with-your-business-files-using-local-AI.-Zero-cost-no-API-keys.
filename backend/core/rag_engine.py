import logging
import requests
import json
from typing import List, Dict, Any, Generator

from backend.services.embeddings import get_embedding
from backend.core.vector_store import VectorStore

# Setup logger
logger = logging.getLogger(__name__)

# Ollama settings
OLLAMA_BASE_URL = "http://localhost:11434"
LLM_MODEL = "llama3.2"

# RAG settings optimized for speed
TOP_K_CHUNKS = 2
MAX_CONTEXT_LENGTH = 1000

SYSTEM_PROMPT = """You are an expert Sales Data Analyst AI Assistant.
You answer questions based ONLY on the provided context from business documents.
Your answers are accurate, concise and professional.
If the answer is not in the context, say: I don't have enough data to answer this.
Never make up data."""


def build_context(chunks: List[Dict[str, Any]]) -> str:
    """Build a clean context string from retrieved chunks."""
    if not chunks:
        return "No relevant data found."

    context_parts = []
    for i, chunk in enumerate(chunks):
        source = chunk["metadata"]["file_name"]
        relevance = chunk["relevance_score"]
        context_parts.append(
            f"[Source {i+1}: {source} | Relevance: {relevance}]\n{chunk['text']}"
        )
    return "\n\n".join(context_parts)


def query_llm(prompt: str) -> str:
    """Send a prompt to Mistral and get a response."""
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": LLM_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "num_predict": 150,
                    "num_ctx": 512,
                },
            },
            timeout=180,
        )
        response.raise_for_status()
        return response.json()["response"].strip()

    except requests.exceptions.ConnectionError:
        logger.error("Ollama is not running!")
        return "Error: AI model is not running. Please start Ollama."
    except Exception as e:
        logger.error(f"LLM query error: {e}")
        return f"Error generating response: {str(e)}"


def query_llm_stream(prompt: str) -> Generator[str, None, None]:
    """Stream response from Mistral word by word for fast feel."""
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": LLM_MODEL,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "num_predict": 150,
                    "num_ctx": 512,
                },
            },
            stream=True,
            timeout=180,
        )
        response.raise_for_status()

        for line in response.iter_lines():
            if line:
                data = json.loads(line)
                if "response" in data:
                    yield data["response"]
                if data.get("done"):
                    break

    except Exception as e:
        logger.error(f"Streaming error: {e}")
        yield f"Error: {str(e)}"


class RAGEngine:
    """The core RAG Engine — connects everything together."""

    def __init__(self):
        self.vector_store = VectorStore()
        logger.info("RAG Engine initialized and ready!")

    def query(
        self,
        question: str,
        conversation_history: List[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Main query function — takes a question, returns a smart answer."""
        logger.info(f"Processing query: {question}")

        # Step 1: Convert question to embedding
        question_embedding = get_embedding(question)
        if not question_embedding:
            return {"answer": "Error generating embedding.", "sources": []}

        # Step 2: Find most relevant chunks
        relevant_chunks = self.vector_store.search(
            query_embedding=question_embedding,
            n_results=TOP_K_CHUNKS,
        )

        if not relevant_chunks:
            return {
                "answer": "No relevant data found. Please upload some business documents first.",
                "sources": [],
            }

        # Step 3: Build context from chunks
        context = build_context(relevant_chunks)
        if len(context) > MAX_CONTEXT_LENGTH:
            context = context[:MAX_CONTEXT_LENGTH] + "..."

        # Step 4: Build conversation history string
        history_text = ""
        if conversation_history:
            for msg in conversation_history[-4:]:
                role = "User" if msg["role"] == "user" else "Assistant"
                history_text += f"{role}: {msg['content']}\n"

        # Step 5: Build the full prompt
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"--- RELEVANT BUSINESS DATA ---\n{context}\n\n"
            f"--- CONVERSATION HISTORY ---\n{history_text}\n"
            f"--- CURRENT QUESTION ---\n"
            f"User: {question}\n"
            f"Assistant:"
        )

        # Step 6: Get answer from Mistral
        answer = query_llm(prompt)

        # Step 7: Return answer with sources
        return {
            "answer": answer,
            "sources": [
                {
                    "file": c["metadata"]["file_name"],
                    "relevance": c["relevance_score"],
                    "preview": c["text"][:100] + "...",
                }
                for c in relevant_chunks
            ],
        }

    def query_stream(
        self,
        question: str,
        conversation_history: List[Dict[str, str]] = None,
    ) -> Generator[str, None, None]:
        """Streaming version — words appear one by one for fast feel!"""
        question_embedding = get_embedding(question)
        if not question_embedding:
            yield "Error generating embedding."
            return

        relevant_chunks = self.vector_store.search(
            query_embedding=question_embedding,
            n_results=TOP_K_CHUNKS,
        )

        if not relevant_chunks:
            yield "No relevant data found. Please upload some business documents first."
            return

        context = build_context(relevant_chunks)
        if len(context) > MAX_CONTEXT_LENGTH:
            context = context[:MAX_CONTEXT_LENGTH] + "..."

        history_text = ""
        if conversation_history:
            for msg in conversation_history[-4:]:
                role = "User" if msg["role"] == "user" else "Assistant"
                history_text += f"{role}: {msg['content']}\n"

        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"--- RELEVANT BUSINESS DATA ---\n{context}\n\n"
            f"--- CONVERSATION HISTORY ---\n{history_text}\n"
            f"--- CURRENT QUESTION ---\n"
            f"User: {question}\n"
            f"Assistant:"
        )

        yield from query_llm_stream(prompt)


# Single instance
rag_engine = RAGEngine()