from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime


class PollOptionModel(BaseModel):
    text: str = Field(..., min_length=1, max_length=100)
    voter_count: int = Field(default=0, ge=0)


class PollDataModel(BaseModel):
    message_id: int = Field(..., gt=0)
    chat_id: int = Field(...)
    question: str = Field(..., min_length=1, max_length=300)
    options: List[str] = Field(..., min_items=2, max_items=10)
    start_time: datetime
    duration: int = Field(..., ge=5, le=3600)
    creator_id: Optional[int] = Field(None, gt=0)
    chat_id_for_next: Optional[int] = Field(None)
    
    class Config:
        arbitrary_types_allowed = True


class PollResultModel(BaseModel):
    poll_id: str = Field(..., min_length=1)
    chat_id: int = Field(...)
    winner_text: str = Field(..., min_length=1)
    timestamp: datetime = Field(default_factory=datetime.now)
    total_voters: int = Field(default=0, ge=0)


class CreatePollRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=300)
    options: List[str] = Field(..., min_items=2, max_items=10)
    duration: Optional[int] = Field(default=None, ge=5, le=3600)
    is_anonymous: bool = Field(default=False)
    allows_multiple_answers: bool = Field(default=False)


class BotResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None