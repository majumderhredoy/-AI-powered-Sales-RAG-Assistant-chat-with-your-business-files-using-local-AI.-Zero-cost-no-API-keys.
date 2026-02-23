import logging
import json
import os
from typing import List, Dict, Any
from datetime import datetime

# Setup logger
logger = logging.getLogger(__name__)

# Memory settings
MAX_HISTORY = 10  # Remember last 10 messages per session
MEMORY_FILE = "data/chat_history.json"


class ConversationMemory:
    """
    Manages conversation history for multiple chat sessions.
    Persists history to disk so it survives restarts!
    """

    def __init__(self):
        self.sessions: Dict[str, List[Dict[str, Any]]] = {}
        self._load_from_disk()
        logger.info("Conversation Memory initialized!")

    def _load_from_disk(self):
        """Load saved conversations from disk on startup."""
        try:
            if os.path.exists(MEMORY_FILE):
                with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                    self.sessions = json.load(f)
                logger.info(f"Loaded {len(self.sessions)} sessions from disk")
        except Exception as e:
            logger.error(f"Error loading memory from disk: {e}")
            self.sessions = {}

    def _save_to_disk(self):
        """Save conversations to disk for persistence."""
        try:
            os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
            with open(MEMORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.sessions, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error saving memory to disk: {e}")

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
    ):
        """
        Add a message to a session's history.
        Role is either 'user' or 'assistant'.
        """
        if session_id not in self.sessions:
            self.sessions[session_id] = []

        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        }

        self.sessions[session_id].append(message)

        # Keep only last MAX_HISTORY messages
        if len(self.sessions[session_id]) > MAX_HISTORY:
            self.sessions[session_id] = self.sessions[session_id][-MAX_HISTORY:]

        self._save_to_disk()
        logger.info(f"Message added to session {session_id} — Total: {len(self.sessions[session_id])}")

    def get_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get full conversation history for a session."""
        return self.sessions.get(session_id, [])

    def get_history_for_rag(self, session_id: str) -> List[Dict[str, str]]:
        """
        Get history formatted for RAG engine.
        Only returns role and content — no timestamps.
        """
        history = self.get_history(session_id)
        return [{"role": m["role"], "content": m["content"]} for m in history]

    def clear_session(self, session_id: str):
        """Clear history for a specific session."""
        if session_id in self.sessions:
            del self.sessions[session_id]
            self._save_to_disk()
            logger.info(f"Cleared session: {session_id}")

    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Get summary of all sessions."""
        summary = []
        for session_id, messages in self.sessions.items():
            if messages:
                summary.append({
                    "session_id": session_id,
                    "message_count": len(messages),
                    "last_message": messages[-1]["timestamp"],
                    "first_question": messages[0]["content"][:50] + "..." if messages else "",
                })
        return summary

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        total_messages = sum(len(msgs) for msgs in self.sessions.values())
        return {
            "total_sessions": len(self.sessions),
            "total_messages": total_messages,
            "max_history_per_session": MAX_HISTORY,
        }


# Single instance
memory = ConversationMemory()