from pydantic import BaseModel, Field, validator
from typing import Optional

class QueryInput(BaseModel):
    question: str = Field(..., min_length=5, max_length=500, description="Mathematics question")
    user_feedback: Optional[str] = Field(None, max_length=200, description="User feedback on previous answer")
    original_answer: Optional[str] = Field(None, description="Original answer being improved")

    @validator('question')
    def validate_question(cls, v):
        if not v.strip():
            raise ValueError('Question cannot be empty')
        
        # Check for question-like structure
        question_indicators = ['?', 'how', 'what', 'why', 'when', 'where', 'solve', 'find', 'calculate']
        if not any(indicator in v.lower() for indicator in question_indicators):
            raise ValueError('Please provide a clear mathematics question')
        
        return v.strip()

class GuardedResponse(BaseModel):
    response: str
    validation_passed: bool = True
    sources: int = 0
    timestamp: str
    validation_warning: Optional[str] = None
