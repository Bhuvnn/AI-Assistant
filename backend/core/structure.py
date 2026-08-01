from pydantic import BaseModel
from typing import Optional

class AIResponse(BaseModel):
    response: str
    memory: Optional[list[str]] = None