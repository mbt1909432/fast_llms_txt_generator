
from pydantic import BaseModel, Field
from typing import Optional, List


class LLMSingleResult(BaseModel):

    file_path: str = Field(..., description="File path")
    file_description: Optional[str] = Field(None, description="File description")


class LLMTxt(BaseModel):

    llms_txt: List[LLMSingleResult]
