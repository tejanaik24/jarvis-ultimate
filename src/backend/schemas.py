from pydantic import BaseModel, EmailStr
from datetime import datetime

class UserBase(BaseModel):
    username: str
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserUpdate(UserBase):
    password: str | None = None
    is_active: bool | None = None

class User(UserBase):
    id: str
    is_active: bool
    last_login: datetime | None = None

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str | None = None

class AgentBase(BaseModel):
    id: str
    name: str
    status: str
    health: int

class AgentCreate(AgentBase):
    pass

class Agent(AgentBase):
    last_update: datetime

    class Config:
        from_attributes = True

class TaskBase(BaseModel):
    id: str
    agent_id: str
    description: str
    status: str
    priority: str
    assigned_to: str

class TaskCreate(TaskBase):
    pass

class Task(TaskBase):
    last_update: datetime

    class Config:
        from_attributes = True

