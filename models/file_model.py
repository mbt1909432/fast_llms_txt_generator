
from typing import List
from pydantic import BaseModel


class FileInfo(BaseModel):
    file_name: str  # File name
    file_content: str  # File content


class FilesInfo(BaseModel):
    files_info: List[FileInfo]