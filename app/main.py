"""API layer: validates requests and calls the search logic."""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, StrictStr, field_validator

from app.search import search

app = FastAPI(title="Software Tool Search", version="1.0.0")
INDEX_PAGE = Path(__file__).parent / "static" / "index.html"


class SearchRequest(BaseModel):
    query: StrictStr = Field(..., max_length=200, examples=["Create a logo and video"])

    @field_validator("query")
    @classmethod
    def must_contain_words(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("query must not be blank")
        if not any(ch.isalpha() for ch in value):
            raise ValueError("query must contain letters, not only numbers or symbols")
        return value


class SearchResult(BaseModel):
    name: str
    category: str
    url: str
    score: float


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    """Return a short, readable message without echoing internals."""
    error = exc.errors()[0]
    if error["type"] == "json_invalid":
        message = "Request body is not valid JSON"
    elif error["type"] == "missing":
        message = 'Send a JSON object with a "query" field'
    elif error["type"] == "string_type":
        message = "query must be a string"
    else:
        message = error["msg"].removeprefix("Value error, ")
    return JSONResponse(status_code=422, content={"error": message})


@app.post("/search", response_model=list[SearchResult])
def search_tools(request: SearchRequest):
    return search(request.query)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(INDEX_PAGE)
