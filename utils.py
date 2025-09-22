
import hashlib
import json
from . import schemas

def generate_deterministic_id(record: schemas.RecordCreate) -> str:
    """Generates a SHA-256 hash from the record's contents."""
    
    record_string = json.dumps(record.dict(), sort_keys=True)
    return hashlib.sha256(record_string.encode("utf-8")).hexdigest()