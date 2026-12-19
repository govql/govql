from pydantic import BaseModel

class EmbeddingModel(BaseModel):
  """
  Embeddings model
  """
  def __init__(self, model_name):
    pass

  def embed(self, text: str) -> list:
    pass
