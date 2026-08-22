from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(min_length=1, max_length=20000)


class ChatRequest(BaseModel):
    model: str = Field(default="auto", max_length=120)
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)
    temperature: float = Field(default=0.2, ge=0, le=2)
    stream: bool = False


class ChatResponse(BaseModel):
    request_id: str
    provider: str
    model: str
    content: str
    estimated_tokens: int
