from typing import List
from pydantic import BaseModel


class GithubFileInfo(BaseModel):

    path: str  # File path
    sha: str  # SHA-1 hash
    size: int  # File size (bytes)
    type: str  # File type
    download_url: str  # Download link
    blob_url: str  # Web view link
    api_url: str  # API link
    file_content: str = ""  # File content


class GithubFilesInFo(BaseModel):

    files_info: List[GithubFileInfo]