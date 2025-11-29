from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class UserBase(BaseModel):
    username: str
    is_active: Optional[bool] = True
    data_limit: Optional[int] = 0
    expire_date: Optional[datetime] = None

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    password: Optional[str] = None
    is_active: Optional[bool] = None
    data_limit: Optional[int] = None
    expire_date: Optional[datetime] = None

class UserOut(UserBase):
    id: int
    data_used: int
    status: str
    created_at: datetime
    is_superuser: bool

    class Config:
        from_attributes = True
