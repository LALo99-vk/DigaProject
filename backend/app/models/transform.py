# backend/app/models/transform.py

from pydantic import BaseModel, Field
from typing import Dict, Optional, List, Literal, Any
from enum import Enum


# ------------------------------
# Output format options
# ------------------------------
class OutputFormat(str, Enum):
    docx = "docx"
    pdf = "pdf"
    txt = "txt"


# ------------------------------
# Transform Request
# ------------------------------
class TransformRequest(BaseModel):
    query: str = Field(..., min_length=3, description="User's query or topic")
    format: OutputFormat = Field(
        default=OutputFormat.docx, description="Desired output format"
    )
    use_docs: bool = Field(True, description="Use uploaded documents as context")
    use_web: bool = Field(False, description="Use web search as context")
    top_k: int = Field(3, ge=1, le=10, description="Number of chunks/results to retrieve")

    # Advanced transformation options
    summarize: bool = Field(False, description="Summarize context before writing")
    expand: bool = Field(False, description="Expand content with more detail")
    tone: Optional[Literal["formal", "informal", "academic", "creative"]] = Field(
        None, description="Desired tone/style of the output"
    )
    add_images: bool = Field(False, description="Insert images into output if possible")
    add_tables: bool = Field(False, description="Insert tables into output if possible")


# ------------------------------
# Transform Metadata
# ------------------------------
class TransformMetadata(BaseModel):
    sources: List[str] = Field(
        default_factory=list,
        description="List of files or URLs used during generation",
    )
    stats: Dict[str, Any] = Field(
        default_factory=dict,
        description="Generation stats: tokens, time, lengths, etc.",
    )


# ------------------------------
# Transform Response
# ------------------------------
class TransformResponse(BaseModel):
    filename: str = Field(..., description="Generated file name")
    path: str = Field(..., description="Server file path for download")
    metadata: TransformMetadata = Field(
        default_factory=TransformMetadata,
        description="Extra information about the generation process",
    )
