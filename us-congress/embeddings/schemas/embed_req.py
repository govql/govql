from typing import Annotated

from pydantic import BaseModel, StringConstraints

class EmbedQueryRequest(BaseModel):
    input: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=6000),
    ]
