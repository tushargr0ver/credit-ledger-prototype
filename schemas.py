import datetime
from pydantic import BaseModel
from typing import List

# Base model for an event
class EventBase(BaseModel):
    event_type: str
    timestamp: datetime.datetime

class Event(EventBase):
    id: int

    class Config:
        orm_mode = True


class RecordCreate(BaseModel):
    project_name: str
    registry: str
    vintage: int
    quantity: int


class Record(RecordCreate):
    id: str
    events: List[Event] = []

    class Config:
        orm_mode = True