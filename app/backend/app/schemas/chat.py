from pydantic import BaseModel, Field


class StreamRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=32000)
    conversation_id: str | None = None  # if None, create new conversation


class ConversationCreate(BaseModel):
    title: str = "New chat"


class ConversationUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
