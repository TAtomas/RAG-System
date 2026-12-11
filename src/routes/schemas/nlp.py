from pydantic import BaseModel, Field
from typing import Optional

class PushRequest(BaseModel):
    
    do_reset: Optional[int] = 0
    page_no: Optional[int] = Field(default=None, ge=1)
    page_size: int = Field(default=50, ge=1, le=50)

class SearchRequest(BaseModel):
    text:str
    limit:Optional[int]=5
