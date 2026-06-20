from typing import Any
from typing import List
from typing import Optional
from typing import Union

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    error: str
    message: str
    detail: Optional[Union[str, dict[str, Any], List[Any]]]
