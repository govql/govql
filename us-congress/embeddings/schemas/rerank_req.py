from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class RerankCandidate(BaseModel):
    bill_id: Annotated[str, StringConstraints(min_length=1)]
    content: Annotated[str, StringConstraints(min_length=1, max_length=6000)]
    relevance: float


class RerankRequest(BaseModel):
    searchQuery: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=6000),
    ]
    candidates: list[RerankCandidate] = Field(max_length=100)
