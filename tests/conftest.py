import os
import pytest
from pytest import FixtureRequest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.backend.models import Base
from src.backend.database import get_db
import src.backend.models

@pytest.fixture(name="db_session")
def db_session_fixture(tmp_path, request: FixtureRequest):
    # Use a unique file-based database for each test
    db_path = tmp_path / f"{request.node.name}.db"
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{db_path}"

    engine = create_engine(
        SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
    )
    Base.metadata.clear() # Clear metadata before dropping and creating tables
    Base.metadata.drop_all(bind=engine) # Drop all tables before creating
    Base.metadata.create_all(bind=engine) # Create tables for this specific file-based db

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()
        os.remove(db_path) # Explicitly remove the database file


@pytest.fixture(name="client")
def client_fixture(db_session):
    from src.backend.main import auth_router, read_root

    test_app = FastAPI()
    test_app.include_router(auth_router, prefix="/auth", tags=["auth"])
    test_app.get("/")(read_root)

    def override_get_db():
        yield db_session

    test_app.dependency_overrides[get_db] = override_get_db
    with TestClient(test_app) as client:
        yield client
    test_app.dependency_overrides.clear()
