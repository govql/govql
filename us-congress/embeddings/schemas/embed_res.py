from pydantic import BaseModel

class EmbeddingResponse(BaseModel):
  model: str
  dimensions: int
  embedding: list[float]

