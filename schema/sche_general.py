from pydantic import BaseModel

class Error(BaseModel):
    reason: str