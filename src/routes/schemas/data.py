from pydantic import BaseModel, Field, model_validator
from typing import Optional

class ProcessRequest(BaseModel):
    
    file_id :str =None
    chunk_size :int = Field(default=2000, ge=200, le=10000)
    overlap_size :int = Field(default=250, ge=0, le=5000)
    do_reset :Optional[int] =0

    @model_validator(mode="after")
    def validate_overlap(self):
        if self.overlap_size >= self.chunk_size:
            raise ValueError("overlap_size must be smaller than chunk_size")
        return self
