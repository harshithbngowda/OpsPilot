from typing import Any
from pydantic import BaseModel


class MCPToolInfo(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any]
