"""
Message Schema for Code Blue System
"""

import json
import uuid
import time
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class CodeBlueEvent:
    """Code Blue trigger event message"""
    event_id: str
    type: str
    zone: str
    device_id: str
    timestamp: int
    
    @classmethod
    def create(cls, zone: str, device_id: str) -> "CodeBlueEvent":
        """Create a new Code Blue event"""
        return cls(
            event_id=str(uuid.uuid4()),
            type="CODE_BLUE",
            zone=zone,
            device_id=device_id,
            timestamp=int(time.time())
        )
    
    def to_json(self) -> str:
        """Serialize to JSON string"""
        return json.dumps(asdict(self))
    
    @classmethod
    def from_json(cls, json_str: str) -> Optional["CodeBlueEvent"]:
        """Deserialize from JSON string"""
        try:
            data = json.loads(json_str)
            return cls(
                event_id=data.get("event_id", ""),
                type=data.get("type", ""),
                zone=data.get("zone", ""),
                device_id=data.get("device_id", ""),
                timestamp=data.get("timestamp", 0)
            )
        except (json.JSONDecodeError, KeyError, TypeError):
            return None
    
    def is_valid(self) -> bool:
        """Validate the event data"""
        return bool(
            self.event_id and
            self.type == "CODE_BLUE" and
            self.zone and
            self.device_id and
            self.timestamp > 0
        )


def validate_payload(json_str: str) -> tuple[bool, Optional[CodeBlueEvent], str]:
    """
    Validate incoming JSON payload
    
    Returns:
        (is_valid, event, error_message)
    """
    event = CodeBlueEvent.from_json(json_str)
    
    if event is None:
        return False, None, "Invalid JSON format"
    
    if not event.is_valid():
        return False, None, "Missing or invalid fields"
    
    return True, event, ""
