"""
Event Logger for Windows Code Blue Announcer
Logs events to file and provides history
"""

import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Any

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.message import CodeBlueEvent


class EventLogger:
    """Logs Code Blue events to file"""
    
    def __init__(self, log_dir: str):
        self.log_dir = log_dir
        self._history: List[Dict[str, Any]] = []
        self._max_history = 100
        
        # Ensure log directory exists
        os.makedirs(log_dir, exist_ok=True)
        
        # Setup file logging
        log_file = os.path.join(log_dir, "codeblue_events.log")
        self._setup_logger(log_file)
    
    def _setup_logger(self, log_file: str):
        """Configure file logger"""
        self._logger = logging.getLogger("codeblue")
        self._logger.setLevel(logging.INFO)
        
        # File handler
        handler = logging.FileHandler(log_file, encoding="utf-8")
        handler.setFormatter(logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s"
        ))
        self._logger.addHandler(handler)
    
    def log_event(self, event: CodeBlueEvent, status: str = "received"):
        """Log a Code Blue event"""
        timestamp = datetime.fromtimestamp(event.timestamp)
        
        log_entry = {
            "event_id": event.event_id,
            "zone": event.zone,
            "device_id": event.device_id[:8] + "...",  # Truncate for privacy
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "status": status,
        }
        
        # Add to history
        self._history.insert(0, log_entry)
        if len(self._history) > self._max_history:
            self._history.pop()
        
        # Write to log file
        self._logger.info(json.dumps(log_entry))
        
        return log_entry
    
    def log_system(self, message: str, level: str = "info"):
        """Log a system message"""
        if level == "error":
            self._logger.error(message)
        elif level == "warning":
            self._logger.warning(message)
        else:
            self._logger.info(message)
    
    def get_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent event history"""
        return self._history[:limit]
    
    def format_event_for_display(self, event: CodeBlueEvent) -> str:
        """Format event for UI display"""
        timestamp = datetime.fromtimestamp(event.timestamp)
        return f"[{timestamp.strftime('%H:%M:%S')}] CODE BLUE - {event.zone}"
