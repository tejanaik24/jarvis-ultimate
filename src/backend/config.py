import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GEMINI_API_KEY: str
    GOOGLE_API_KEY: str | None = None # Allow Google API key if present in environment
    DATABASE_URL: str = "sqlite:///./commander.db"
    FASTAPI_PORT: int = 8766
    SECRET_KEY: str = "your-super-secret-key" # IMPORTANT: Change this in production
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = os.path.join(os.getcwd(), ".env")

settings = Settings()