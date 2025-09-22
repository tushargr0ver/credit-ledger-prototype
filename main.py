
from typing import List
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .database import SessionLocal, engine


models.Base.metadata.create_all(bind=engine)

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/records", response_model=schemas.Record, status_code=201)
def create_new_record(record: schemas.RecordCreate, db: Session = Depends(get_db)):
    """
    Creates a new carbon record.
    Generates a deterministic ID. If a record with the same content exists,
    it returns the existing record without creating a new one.
    """
    return crud.create_record(db=db, record=record)

@app.get("/records/{id}", response_model=schemas.Record)
def read_record(id: str, db: Session = Depends(get_db)):
    """
    Retrieves a single record by its unique deterministic ID,
    including its full history of events.
    """
    db_record = crud.get_record(db, record_id=id)
    if db_record is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return db_record

@app.post("/records/{id}/retire", response_model=schemas.Record)
def retire_existing_record(id: str, db: Session = Depends(get_db)):
    """
    Retires a carbon record by adding a 'RETIRED' event.
    This operation is idempotent; retiring an already-retired record
    will have no effect.
    """
    retired_record = crud.retire_record(db, record_id=id)
    if retired_record is None:
        raise HTTPException(status_code=404, detail="Record not found to retire")
    return retired_record