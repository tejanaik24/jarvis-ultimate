from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.orm import relationship
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Agent(Base):
    __tablename__ = "agents"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    status = Column(String)
    health = Column(Integer)
    last_update = Column(DateTime, default=func.now())

class Task(Base):
    __tablename__ = "tasks"
    id = Column(String, primary_key=True, index=True)
    agent_id = Column(String, index=True)
    description = Column(String)
    status = Column(String)
    priority = Column(String)
    assigned_to = Column(String)
    last_update = Column(DateTime, default=func.now())

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    email = Column(String, unique=True, index=True)
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime, default=func.now())
