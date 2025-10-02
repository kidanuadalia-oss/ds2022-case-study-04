import hashlib
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, validator

class SurveySubmission(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    age: int = Field(..., ge=13, le=120)
    consent: bool = Field(..., description="Must be true to accept")
    rating: int = Field(..., ge=1, le=5)
    comments: Optional[str] = Field(None, max_length=1000)
    source: Optional[str] = Field("other", description="Source of submission")
    user_agent: Optional[str] = Field(None, description="Browser or client identifier")
    submission_id: Optional[str] = Field(None, description="Idempotency key for deduplication")


    @validator("comments")
    def _strip_comments(cls, v):
        return v.strip() if isinstance(v, str) else v

    @validator("consent")
    def _must_consent(cls, v):
        if v is not True:
            raise ValueError("consent must be true")
        return v

    @validator("source")
    def _validate_source(cls, v):
        if v and v not in ["web", "mobile", "other"]:
            raise ValueError("source must be one of: web, mobile, other")
        return v

    def hash_pii(self):
        """Hash PII fields (email and age) using SHA-256"""
        email_hash = hashlib.sha256(self.email.encode()).hexdigest()
        age_hash = hashlib.sha256(str(self.age).encode()).hexdigest()
        return {
            "email_hash": email_hash,
            "age_hash": age_hash
        }

    def generate_submission_id(self):
        """Generate submission_id if not provided"""
        if hasattr(self, 'submission_id') and self.submission_id:
            return self.submission_id
        
        # Create hash from email + current date-hour
        now = datetime.now()
        date_hour = now.strftime("%Y%m%d%H")
        hash_input = f"{self.email}{date_hour}"
        return hashlib.sha256(hash_input.encode()).hexdigest()
        
#Good example of inheritance
class StoredSurveyRecord(SurveySubmission):
    submission_id: str = Field(..., description="Idempotency key for deduplication")
    received_at: datetime
    ip: str
    email_hash: str
    age_hash: str