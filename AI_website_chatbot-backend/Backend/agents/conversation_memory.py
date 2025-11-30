"""
Conversation Buffer Memory System for Caze Labs AI Chatbot
Maintains conversation context and history for follow-up questions.
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
import pickle

logger = logging.getLogger(__name__)

@dataclass
class ConversationTurn:
    """Represents a single turn in a conversation."""
    turn_id: str
    user_message: str
    ai_response: str
    conversation_type: str
    confidence: float
    sources: Dict[str, List[str]]
    suggested_actions: List[str]
    processing_time: float
    timestamp: str
    metadata: Dict[str, Any]

@dataclass
class ConversationSession:
    """Represents a complete conversation session."""
    session_id: str
    user_id: Optional[str]
    created_at: str
    last_updated: str
    turns: List[ConversationTurn]
    session_metadata: Dict[str, Any]
    
    def add_turn(self, turn: ConversationTurn):
        """Add a new turn to the conversation."""
        self.turns.append(turn)
        self.last_updated = datetime.now().isoformat()
    
    def get_recent_context(self, max_turns: int = 5) -> str:
        """Get recent conversation context as formatted string."""
        if not self.turns:
            return ""
        
        recent_turns = self.turns[-max_turns:]
        context_parts = []
        
        for turn in recent_turns:
            context_parts.append(f"User: {turn.user_message}")
            context_parts.append(f"Assistant: {turn.ai_response[:200]}...")
        
        return "\n".join(context_parts)
    
    def get_conversation_summary(self) -> Dict[str, Any]:
        """Get a summary of the conversation."""
        if not self.turns:
            return {
                "session_id": self.session_id,
                "total_turns": 0,
                "conversation_types": {},
                "created_at": self.created_at
            }
        
        # Count conversation types
        type_counts = {}
        for turn in self.turns:
            conv_type = turn.conversation_type
            type_counts[conv_type] = type_counts.get(conv_type, 0) + 1
        
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "total_turns": len(self.turns),
            "conversation_types": type_counts,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
            "average_confidence": sum(turn.confidence for turn in self.turns) / len(self.turns),
            "total_processing_time": sum(turn.processing_time for turn in self.turns)
        }

class ConversationBufferMemory:
    """
    Buffer memory system for maintaining conversation context.
    Stores conversation history and provides context for follow-up questions.
    """
    
    def __init__(self, 
                 max_sessions: int = 1000,
                 max_turns_per_session: int = 50,
                 session_timeout_hours: int = 24,
                 persist_directory: Optional[str] = None):
        """
        Initialize conversation buffer memory.
        
        Args:
            max_sessions: Maximum number of sessions to keep in memory
            max_turns_per_session: Maximum turns per session
            session_timeout_hours: Hours after which inactive sessions expire
            persist_directory: Directory to persist conversations (optional)
        """
        self.max_sessions = max_sessions
        self.max_turns_per_session = max_turns_per_session
        self.session_timeout = timedelta(hours=session_timeout_hours)
        self.persist_directory = Path(persist_directory) if persist_directory else None
        
        # In-memory storage
        self.sessions: Dict[str, ConversationSession] = {}
        
        # Load persisted sessions if directory exists
        if self.persist_directory:
            self.persist_directory.mkdir(exist_ok=True)
            self._load_sessions()
        
        logger.info(f"ConversationBufferMemory initialized with {len(self.sessions)} sessions")
    
    def create_session(self, session_id: str, user_id: Optional[str] = None) -> ConversationSession:
        """Create a new conversation session."""
        session = ConversationSession(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.now().isoformat(),
            last_updated=datetime.now().isoformat(),
            turns=[],
            session_metadata={}
        )
        
        self.sessions[session_id] = session
        self._cleanup_old_sessions()
        
        logger.info(f"Created new session: {session_id}")
        return session
    
    def get_session(self, session_id: str) -> Optional[ConversationSession]:
        """Get an existing session or None if not found."""
        return self.sessions.get(session_id)
    
    def get_or_create_session(self, session_id: str, user_id: Optional[str] = None) -> ConversationSession:
        """Get existing session or create new one."""
        session = self.get_session(session_id)
        if session is None:
            session = self.create_session(session_id, user_id)
        return session
    
    def add_conversation_turn(self,
                            session_id: str,
                            user_message: str,
                            ai_response: str,
                            conversation_type: str,
                            confidence: float,
                            sources: Dict[str, List[str]],
                            suggested_actions: List[str],
                            processing_time: float,
                            metadata: Dict[str, Any],
                            user_id: Optional[str] = None) -> ConversationTurn:
        """Add a new conversation turn to a session."""
        
        # Get or create session
        session = self.get_or_create_session(session_id, user_id)
        
        # Create turn
        turn = ConversationTurn(
            turn_id=f"{session_id}_turn_{len(session.turns) + 1}",
            user_message=user_message,
            ai_response=ai_response,
            conversation_type=conversation_type,
            confidence=confidence,
            sources=sources,
            suggested_actions=suggested_actions,
            processing_time=processing_time,
            timestamp=datetime.now().isoformat(),
            metadata=metadata
        )
        
        # Add turn to session
        session.add_turn(turn)
        
        # Limit turns per session
        if len(session.turns) > self.max_turns_per_session:
            session.turns = session.turns[-self.max_turns_per_session:]
        
        # Persist if enabled
        if self.persist_directory:
            self._persist_session(session)
        
        logger.info(f"Added turn to session {session_id}: {len(session.turns)} total turns")
        return turn
    
    def get_conversation_context(self, session_id: str, max_turns: int = 5) -> str:
        """Get recent conversation context for a session."""
        session = self.get_session(session_id)
        if session is None:
            return ""
        
        return session.get_recent_context(max_turns)
    
    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get summary of a conversation session."""
        session = self.get_session(session_id)
        if session is None:
            return None
        
        return session.get_conversation_summary()
    
    def get_all_sessions(self) -> Dict[str, Dict[str, Any]]:
        """Get summaries of all active sessions."""
        return {
            session_id: session.get_conversation_summary()
            for session_id, session in self.sessions.items()
        }
    
    def clear_session(self, session_id: str) -> bool:
        """Clear a specific session."""
        if session_id in self.sessions:
            del self.sessions[session_id]
            
            # Remove persisted file if exists
            if self.persist_directory:
                session_file = self.persist_directory / f"{session_id}.json"
                if session_file.exists():
                    session_file.unlink()
            
            logger.info(f"Cleared session: {session_id}")
            return True
        return False
    
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions and return count of cleaned sessions."""
        current_time = datetime.now()
        expired_sessions = []
        
        for session_id, session in self.sessions.items():
            # Parse last_updated timestamp
            try:
                last_updated = datetime.fromisoformat(session.last_updated)
                hours_since_update = (current_time - last_updated).total_seconds() / 3600
                
                if hours_since_update > self.session_timeout_hours:
                    expired_sessions.append(session_id)
            except (ValueError, AttributeError):
                # If timestamp parsing fails, consider it expired
                expired_sessions.append(session_id)
        
        # Remove expired sessions
        cleaned_count = 0
        for session_id in expired_sessions:
            if self.clear_session(session_id):
                cleaned_count += 1
        
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} expired sessions")
        
        return cleaned_count
    
    def clear_all_sessions(self):
        """Clear all sessions."""
        self.sessions.clear()
        
        # Clear persisted files
        if self.persist_directory:
            for file in self.persist_directory.glob("*.json"):
                file.unlink()
        
        logger.info("Cleared all sessions")
    
    def _cleanup_old_sessions(self):
        """Remove old and excess sessions."""
        current_time = datetime.now()
        
        # Remove expired sessions
        expired_sessions = []
        for session_id, session in self.sessions.items():
            last_updated = datetime.fromisoformat(session.last_updated)
            if current_time - last_updated > self.session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            self.clear_session(session_id)
        
        # Remove excess sessions (keep most recent)
        if len(self.sessions) > self.max_sessions:
            # Sort by last_updated and keep most recent
            sorted_sessions = sorted(
                self.sessions.items(),
                key=lambda x: x[1].last_updated,
                reverse=True
            )
            
            sessions_to_keep = dict(sorted_sessions[:self.max_sessions])
            sessions_to_remove = [
                session_id for session_id in self.sessions.keys()
                if session_id not in sessions_to_keep
            ]
            
            for session_id in sessions_to_remove:
                self.clear_session(session_id)
        
        logger.info(f"Cleanup complete: {len(self.sessions)} active sessions")
    
    def _persist_session(self, session: ConversationSession):
        """Persist a session to disk."""
        if not self.persist_directory:
            return
        
        try:
            session_file = self.persist_directory / f"{session.session_id}.json"
            with open(session_file, 'w', encoding='utf-8') as f:
                # Convert to dict for JSON serialization
                session_dict = asdict(session)
                json.dump(session_dict, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to persist session {session.session_id}: {e}")
    
    def _load_sessions(self):
        """Load persisted sessions from disk."""
        if not self.persist_directory or not self.persist_directory.exists():
            return
        
        try:
            for session_file in self.persist_directory.glob("*.json"):
                with open(session_file, 'r', encoding='utf-8') as f:
                    session_dict = json.load(f)
                
                # Convert back to dataclass
                turns = [ConversationTurn(**turn) for turn in session_dict['turns']]
                session = ConversationSession(
                    session_id=session_dict['session_id'],
                    user_id=session_dict['user_id'],
                    created_at=session_dict['created_at'],
                    last_updated=session_dict['last_updated'],
                    turns=turns,
                    session_metadata=session_dict['session_metadata']
                )
                
                self.sessions[session.session_id] = session
            
            logger.info(f"Loaded {len(self.sessions)} persisted sessions")
            
        except Exception as e:
            logger.error(f"Failed to load persisted sessions: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory system statistics."""
        if not self.sessions:
            return {
                "total_sessions": 0,
                "total_turns": 0,
                "average_turns_per_session": 0,
                "memory_usage": "0 MB"
            }
        
        total_turns = sum(len(session.turns) for session in self.sessions.values())
        avg_turns = total_turns / len(self.sessions) if self.sessions else 0
        
        return {
            "total_sessions": len(self.sessions),
            "total_turns": total_turns,
            "average_turns_per_session": round(avg_turns, 2),
            "max_sessions": self.max_sessions,
            "max_turns_per_session": self.max_turns_per_session,
            "session_timeout_hours": self.session_timeout.total_seconds() / 3600,
            "persist_enabled": self.persist_directory is not None
        }
