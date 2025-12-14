"""LLM Call Logger - logs all Claude API calls per game session."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Any
import threading


class LLMLogger:
    """
    Logs all LLM (Claude) API calls to a JSONL file per game session.
    Each game gets a new file: game_1.jsonl, game_2.jsonl, etc.
    """

    def __init__(self, session_id: str, log_dir: str = "logs/games"):
        self.session_id = session_id
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Determine game number
        self.game_number = self._get_next_game_number()
        self.log_file = self.log_dir / f"game_{self.game_number}.jsonl"

        # Track current game day (updated externally)
        self.current_day = 1

        # Thread lock for safe concurrent writes
        self._lock = threading.Lock()

        # Write session start entry
        self._write_entry({
            "type": "session_start",
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "game_number": self.game_number,
        })

    def _get_next_game_number(self) -> int:
        """Get the next available game number."""
        existing_files = list(self.log_dir.glob("game_*.jsonl"))
        if not existing_files:
            return 1

        # Extract numbers from existing files
        numbers = []
        for f in existing_files:
            try:
                num = int(f.stem.replace("game_", ""))
                numbers.append(num)
            except ValueError:
                continue

        return max(numbers, default=0) + 1

    def _write_entry(self, entry: dict) -> None:
        """Write a single entry to the log file."""
        with self._lock:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def log_call(
        self,
        agent_name: str,
        prompt: str,
        response: str,
        model: str,
        tokens_in: int = 0,
        tokens_out: int = 0,
        temperature: float = 0.7,
        duration_ms: float = 0,
        metadata: Optional[dict] = None,
    ) -> None:
        """
        Log a Claude API call.

        Args:
            agent_name: Name of the agent making the call (e.g., "EventGenerator")
            prompt: The user message sent to Claude
            response: Claude's response text
            model: Model ID used
            tokens_in: Input tokens
            tokens_out: Output tokens
            temperature: Temperature setting
            duration_ms: Call duration in milliseconds
            metadata: Additional context (event_id, entity_id, etc.)
        """
        entry = {
            "type": "llm_call",
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "game_day": self.current_day,
            "agent": agent_name,
            "model": model,
            "temperature": temperature,
            "tokens": {
                "input": tokens_in,
                "output": tokens_out,
                "total": tokens_in + tokens_out,
            },
            "duration_ms": duration_ms,
            "prompt": prompt,
            "response": response,
        }

        if metadata:
            entry["metadata"] = metadata

        self._write_entry(entry)

    def log_event(
        self,
        event_type: str,
        data: dict,
    ) -> None:
        """
        Log a game event (decision, consequence, etc.).

        Args:
            event_type: Type of event (e.g., "decision", "consequence", "game_over")
            data: Event-specific data
        """
        entry = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "game_day": self.current_day,
            "data": data,
        }
        self._write_entry(entry)

    def set_day(self, day: int) -> None:
        """Update the current game day."""
        self.current_day = day

    def end_session(self, reason: str = "completed") -> None:
        """Log session end."""
        self._write_entry({
            "type": "session_end",
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "game_number": self.game_number,
            "final_day": self.current_day,
            "reason": reason,
        })


# Global logger instance (set when game session starts)
_current_logger: Optional[LLMLogger] = None


def get_logger() -> Optional[LLMLogger]:
    """Get the current LLM logger instance."""
    return _current_logger


def set_current_session(session_id: str) -> LLMLogger:
    """Set up logger for a new game session."""
    global _current_logger
    _current_logger = LLMLogger(session_id)
    return _current_logger


def log_llm_call(
    agent_name: str,
    prompt: str,
    response: str,
    model: str,
    tokens_in: int = 0,
    tokens_out: int = 0,
    temperature: float = 0.7,
    duration_ms: float = 0,
    metadata: Optional[dict] = None,
) -> None:
    """Convenience function to log a call using the current logger."""
    logger = get_logger()
    if logger:
        logger.log_call(
            agent_name=agent_name,
            prompt=prompt,
            response=response,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            temperature=temperature,
            duration_ms=duration_ms,
            metadata=metadata,
        )
