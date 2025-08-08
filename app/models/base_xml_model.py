from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.utils.timezone import get_current_time


class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[Any, Any]] = None
    file_path: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: get_current_time().isoformat())
