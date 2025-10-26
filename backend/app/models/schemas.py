from typing import List, Annotated
from pydantic import BaseModel, Field

# ------------------------------
# Upload API Schemas
# ------------------------------
class UploadResponse(BaseModel):
    filename: str = Field(..., description="Name of the uploaded file")
    text_items: List[str] = Field(..., description="Extracted text chunks from the file")
    count: int = Field(..., description="Number of text chunks extracted")

# ------------------------------
# Indexing API Schemas
# ------------------------------
class IndexPayload(BaseModel):
    texts: Annotated[List[str], Field(min_length=1, description="List of text chunks to index")]

class IndexResponse(BaseModel):
    indexed: int = Field(..., description="Number of chunks successfully indexed")

# ------------------------------
# Query API Schemas
# ------------------------------
class QueryPayload(BaseModel):
    query: Annotated[str, Field(min_length=1, description="User's query string")]
    top_k: Annotated[int, Field(ge=1, le=50, description="Number of top results to return")] = 3
    min_similarity: Annotated[float, Field(ge=0.0, le=1.0, description="Minimum similarity threshold (0–1)")] = 0.0

class QueryResultItem(BaseModel):
    text: str = Field(..., description="Retrieved text chunk")
    score: Annotated[float, Field(ge=0.0, le=1.0, description="Cosine similarity score")]

class QueryResponse(BaseModel):
    results: List[QueryResultItem] = Field(..., description="List of retrieved results with scores")
