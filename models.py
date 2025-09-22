
import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class Record(Base):
    __tablename__ = "records"

    id = Column(String, primary_key=True, index=True)
    project_name = Column(String)
    registry = Column(String)
    vintage = Column(Integer)
    quantity = Column(Integer)

    events = relationship("Event", back_populates="record", cascade="all, delete-orphan")

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    record_id = Column(String, ForeignKey("records.id"))

    record = relationship("Record", back_populates="events")