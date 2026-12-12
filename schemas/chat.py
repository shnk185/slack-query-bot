from pydantic import BaseModel


class ChatRequest(BaseModel):
    query: str

class ChatMessage(BaseModel):
    text: str
    channel_id: str
    thread_ts: str
    ts: str
    user_id: str