# RUP Commander Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a complete mobile command center for Teja to control the Ruflo agent ecosystem from his phone.

**Architecture:** A React Native mobile app communicates with a FastAPI backend. The backend integrates with Ruflo MCP, Coqui TTS for TTS, and local Whisper for STT, providing real-time updates via WebSockets and storing data in SQLite.

**Tech Stack:** React Native, Expo, FastAPI, SQLite, WebSockets, Coqui TTS, OpenAI Whisper (local), Python, systemd, Tailscale.

---

### Task 1: Backend Initialization and Basic Structure

**Files:**
- Create: `backend/main.py`
- Create: `backend/database.py`
- Create: `backend/models.py`
- Create: `backend/crud.py`
- Create: `backend/config.py`
- Create: `backend/requirements.txt`
- Create: `backend/systemd/ruflocommander.service`
- Modify: `~/RUP/.env`

- [ ] **Step 1: Create `backend` directory and `requirements.txt`**

```bash
mkdir -p backend/systemd
echo "fastapi==0.110.0
uvicorn==0.29.0
sqlalchemy==2.0.29
pydantic-settings==2.2.1
python-dotenv==1.0.1" > backend/requirements.txt
```


- [ ] **Step 3: Create `backend/config.py` for environment variables**

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GEMINI_API_KEY: str
    DATABASE_URL: str = "sqlite:///./commander.db"
    FASTAPI_PORT: int = 8766

    class Config:
        env_file = "/home/ubuntu/RUP/.env"

settings = Settings()
```

- [ ] **Step 4: Create `backend/database.py` for SQLite setup**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 5: Create `backend/models.py` for SQLAlchemy models (Agent, Task)**

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.ext.declarative import declarative_base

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
```

- [ ] **Step 6: Create `backend/crud.py` for database operations**

- [ ] **Step 6.1: Define `User` model in `backend/models.py` and implement CRUD operations for users in `backend/crud.py`**

    **Files:**
    - Modify: `backend/models.py`
    - Modify: `backend/crud.py`

    ```python
    # backend/models.py (add after Task model)
    from sqlalchemy import Column, String, Boolean, DateTime, func
    from sqlalchemy.orm import relationship # Add this import

    class User(Base):
        __tablename__ = "users"
        id = Column(String, primary_key=True, index=True)
        username = Column(String, unique=True, index=True)
        hashed_password = Column(String)
        email = Column(String, unique=True, index=True)
        is_active = Column(Boolean, default=True)
        last_login = Column(DateTime, default=func.now())
    ```

    ```python
    # backend/crud.py (add user CRUD functions and password hashing)
    from passlib.context import CryptContext
    from datetime import datetime # Add this import

    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def get_password_hash(password: str) -> str:
        return pwd_context.hash(password)

    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    def get_user(db: Session, user_id: str):
        return db.query(models.User).filter(models.User.id == user_id).first()

    def get_user_by_username(db: Session, username: str):
        return db.query(models.User).filter(models.User.username == username).first()

    def create_user(db: Session, user_data: dict):
        hashed_password = get_password_hash(user_data["password"])
        db_user = models.User(hashed_password=hashed_password, **{k: v for k, v in user_data.items() if k != "password"})
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user

    def update_user(db: Session, user_id: str, user_data: dict):
        db_user = db.query(models.User).filter(models.User.id == user_id).first()
        if db_user:
            for key, value in user_data.items():
                setattr(db_user, key, value)
            db_user.last_login = datetime.now() # Update last login on any update
            db.commit()
            db.refresh(db_user)
        return db_user

    def delete_user(db: Session, user_id: str):
        db_user = db.query(models.User).filter(models.User.id == user_id).first()
        if db_user:
            db.delete(db_user)
            db.commit()
        return db_user
    ```

- [ ] **Step 6.2: Update `backend/config.py` with JWT settings**

    **Files:**
    - Modify: `backend/config.py`

    ```python
    # backend/config.py (add after FASTAPI_PORT)
    SECRET_KEY: str = "your-super-secret-key" # IMPORTANT: Change this in production
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ```
    *(NOTE: Generate a strong, random secret key for production.)*

```python
from sqlalchemy.orm import Session
from . import models

def get_agent(db: Session, agent_id: str):
    return db.query(models.Agent).filter(models.Agent.id == agent_id).first()

def get_agents(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Agent).offset(skip).limit(limit).all()

def create_agent(db: Session, agent_data: dict):
    db_agent = models.Agent(**agent_data)
    db.add(db_agent)
    db.commit()
    db.refresh(db_agent)
    return db_agent

def update_agent(db: Session, agent_id: str, agent_data: dict):
    db_agent = db.query(models.Agent).filter(models.Agent.id == agent_id).first()
    if db_agent:
        for key, value in agent_data.items():
            setattr(db_agent, key, value)
        db_agent.last_update = func.now()
        db.commit()
        db.refresh(db_agent)
    return db_agent

def delete_agent(db: Session, agent_id: str):
    db_agent = db.query(models.Agent).filter(models.Agent.id == agent_id).first()
    if db_agent:
        db.delete(db_agent)
        db.commit()
    return db_agent

def get_task(db: Session, task_id: str):
    return db.query(models.Task).filter(models.Task.id == task_id).first()

def get_tasks(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Task).offset(skip).limit(limit).all()

def create_task(db: Session, task_data: dict):
    db_task = models.Task(**task_data)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

def update_task(db: Session, task_id: str, task_data: dict):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if db_task:
        for key, value in task_data.items():
            setattr(db_task, key, value)
        db_task.last_update = func.now()
        db.commit()
        db.refresh(db_task)
    return db_task

def delete_task(db: Session, task_id: str):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if db_task:
        db.delete(db_task)
        db.commit()
    return db_task
```

- [ ] **Step 7: Create `backend/main.py` for FastAPI app with CORS and basic endpoints**

```python
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from . import models, crud, database, config
from pydantic import BaseModel
import uvicorn

# Initialize FastAPI app
app = FastAPI()

# Get settings
settings = config.settings

# CORS Middleware
origins = [
    "http://localhost",
    "http://localhost:8081", # For React Native development server
    # Add your mobile app's production URL here when deployed
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables
models.Base.metadata.create_all(bind=database.engine)

# Dependency to get DB session
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic models for request/response
class AgentBase(BaseModel):
    id: str
    name: str
    status: str
    health: int

class AgentCreate(AgentBase):
    pass

class Agent(AgentBase):
    last_update: str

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
    last_update: str

    class Config:
        from_attributes = True

@app.get("/")
async def read_root():
    return {"message": "Welcome to RUP Commander Backend!"}

# Agent Endpoints
@app.post("/agents/", response_model=Agent)
def create_agent(agent: AgentCreate, db: Session = Depends(get_db)):
    db_agent = crud.get_agent(db, agent_id=agent.id)
    if db_agent:
        raise HTTPException(status_code=400, detail="Agent ID already registered")
    return crud.create_agent(db=db, agent_data=agent.model_dump())

@app.get("/agents/", response_model=list[Agent])
def read_agents(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    agents = crud.get_agents(db, skip=skip, limit=limit)
    return agents

@app.get("/agents/{agent_id}", response_model=Agent)
def read_agent(agent_id: str, db: Session = Depends(get_db)):
    db_agent = crud.get_agent(db, agent_id=agent_id)
    if db_agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return db_agent

@app.put("/agents/{agent_id}", response_model=Agent)
def update_agent(agent_id: str, agent: AgentCreate, db: Session = Depends(get_db)):
    db_agent = crud.update_agent(db=db, agent_id=agent_id, agent_data=agent.model_dump())
    if db_agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return db_agent

@app.delete("/agents/{agent_id}")
def delete_agent(agent_id: str, db: Session = Depends(get_db)):
    db_agent = crud.delete_agent(db=db, agent_id=agent_id)
    if db_agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"message": "Agent deleted successfully"}

# Task Endpoints
@app.post("/tasks/", response_model=Task)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    db_task = crud.get_task(db, task_id=task.id)
    if db_task:
        raise HTTPException(status_code=400, detail="Task ID already registered")
    return crud.create_task(db=db, task_data=task.model_dump())

@app.get("/tasks/", response_model=list[Task])
def read_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    tasks = crud.get_tasks(db, skip=skip, limit=limit)
    return tasks

@app.get("/tasks/{task_id}", response_model=Task)
def read_task(task_id: str, db: Session = Depends(get_db)):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task

@app.put("/tasks/{task_id}", response_model=Task)
def update_task(task_id: str, task: TaskCreate, db: Session = Depends(get_db)):
    db_task = crud.update_task(db=db, task_id=task_id, task_data=task.model_dump())
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task

@app.delete("/tasks/{task_id}")
def delete_task(task_id: str, db: Session = Depends(get_db)):
    db_task = crud.delete_task(db=db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.FASTAPI_PORT)
```

- [ ] **Step 8: Create `backend/systemd/ruflocommander.service` for systemd service**

```
[Unit]
Description=RUP Commander FastAPI Backend
After=network.target

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/RUP/backend
ExecStart=/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8766
Restart=always
Environment="PATH=/home/ubuntu/.nvm/versions/node/v20.11.0/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games:/snap/bin:/snap/bin"

[Install]
WantedBy=multi-user.target
```

- [ ] **Step 9: Run FastAPI backend**

```bash
cd backend && pip install -r requirements.txt && python3 main.py
```
Expected: FastAPI server starts on port 8766. You can access http://localhost:8766 to see "Welcome to RUP Commander Backend!".

- [ ] **Step 10: Commit**

```bash
git add backend/ backend/systemd/ ~/RUP/.env
git commit -m "feat: setup initial FastAPI backend with CRUD for agents and tasks"
```

### Task 2: Backend WebSocket Integration

**Files:**
- Modify: `backend/main.py`
- Create: `backend/websockets.py`

- [ ] **Step 1: Create `backend/websockets.py` for WebSocket connection manager**

```python
from typing import List
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()
```

- [ ] **Step 2: Modify `backend/main.py` to add WebSocket endpoint**

```python
# ... (existing imports)
from fastapi import WebSocket, WebSocketDisconnect
from .websockets import manager
# ... (existing app setup)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"You said: {data}", websocket)
            await manager.broadcast(f"Client says: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"Client left the chat")
```
*(NOTE: Insert this code block at the end of `backend/main.py`)*

- [ ] **Step 3: Test WebSocket endpoint**

Run the FastAPI app again. Use a WebSocket client (e.g., Postman, websocat CLI, or a simple HTML page) to connect to `ws://localhost:8766/ws`. Send a message and verify that the server echoes it back and broadcasts it to other connected clients.

- [ ] **Step 4: Commit**

```bash
git add backend/main.py backend/websockets.py
git commit -m "feat: add WebSocket endpoint for real-time communication"
```

### Task 3: Coqui TTS Integration

**Files:**
- Modify: `backend/main.py`
- Create: `backend/voice.py`

- [ ] **Step 1: Install Coqui TTS and its dependencies**

```bash
cd backend && pip install TTS==0.22.0 # Or the latest compatible version
# You might also need espeak and other system dependencies for Coqui TTS
# sudo apt-get update && sudo apt-get install espeak
```

- [ ] **Step 2: Create `backend/voice.py` for ElevenLabs TTS and Whisper STT**

```python
import os
from elevenlabs import generate, set_api_key
import whisper

class VoiceManager:
    def __init__(self, elevenlabs_api_key: str):
        set_api_key(elevenlabs_api_key)
        self.whisper_model = whisper.load_model("base") # Or "small", "medium" for better accuracy

    async def text_to_speech(self, text: str, voice_id: str = "pNInz6obpgDQGXXSN5Cg"): # Replace with RUP's voice_id
        audio = generate(text=text, voice=voice_id)
        # In a real application, save to a temporary file or stream
        # For now, we'll return the audio bytes.
        return audio

    async def speech_to_text(self, audio_file_path: str, language: str = None):
        result = self.whisper_model.transcribe(audio_file_path, language=language)
        return result["text"]

# This will be initialized in main.py
voice_manager = None
```

- [ ] **Step 3: Modify `backend/main.py` to integrate ElevenLabs TTS**

```python
# ... (existing imports)
from .voice import VoiceManager, voice_manager
# ... (existing app setup)

@app.on_event("startup")
async def startup_event():
    global voice_manager
    voice_manager = VoiceManager(elevenlabs_api_key=settings.ELEVENLABS_API_KEY)

# ... (add new endpoint for TTS)
from fastapi.responses import StreamingResponse
import io

@app.post("/speak")
async def speak(text: str):
    if not voice_manager:
        raise HTTPException(status_code=500, detail="Voice manager not initialized")

    audio_bytes = await voice_manager.text_to_speech(text)
    return StreamingResponse(io.BytesIO(audio_bytes), media_type="audio/mpeg")

# ... (add new endpoint for STT - to be fully implemented later with file upload)
@app.post("/transcribe")
async def transcribe_audio():
    # Placeholder: Actual implementation will handle audio file upload
    return {"message": "STT endpoint - upload audio here"}
```
*(NOTE: Replace `voice_id` with RUP's ElevenLabs voice ID in `backend/voice.py`)*

- [ ] **Step 4: Test ElevenLabs TTS endpoint**

Run the FastAPI app. Make a POST request to `http://localhost:8766/speak` with `text="Hello, Teja. I am RUP."` as the body. Verify you receive an audio stream and can play it back.

- [ ] **Step 5: Commit**

```bash
git add backend/main.py backend/voice.py
git commit -m "feat: integrate ElevenLabs API for text-to-speech"
```

### Task 4: Whisper Local STT Integration

**Files:**
- Modify: `backend/main.py`
- Modify: `backend/voice.py`
- Modify: `backend/requirements.txt`

- [ ] **Step 1: Install Whisper Python package and PyTorch (if not already installed)**

```bash
cd backend
pip install openai-whisper==1.1.0 # Or the latest compatible version
# Install PyTorch (CPU only, if GPU is not available or desired)
pip install torch==2.2.1 torchvision==0.17.1 torchaudio==2.2.1 --index-url https://download.pytorch.org/whl/cpu
```
*(NOTE: Choose the appropriate PyTorch installation based on your system (CPU/GPU). You may need to update `backend/requirements.txt`.)*

- [ ] **Step 2: Modify `backend/main.py` to handle audio file uploads for transcription**

```python
# ... (existing imports)
from fastapi import File, UploadFile
import shutil
import tempfile
# ... (existing app setup)

@app.post("/transcribe")
async def transcribe_audio(audio_file: UploadFile = File(...)):
    if not voice_manager:
        raise HTTPException(status_code=500, detail="Voice manager not initialized")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
        shutil.copyfileobj(audio_file.file, tmp_file)
        tmp_file_path = tmp_file.name

    try:
        transcribed_text = await voice_manager.speech_to_text(tmp_file_path)
    finally:
        os.unlink(tmp_file_path) # Clean up the temporary file

    return {"text": transcribed_text}
```

- [ ] **Step 3: Test Whisper STT endpoint**

Run the FastAPI app. Make a POST request to `http://localhost:8766/transcribe` with an audio file (e.g., a `.wav` file of you speaking Telugu or English) in the request body (form-data, field name `audio_file`). Verify you receive the transcribed text.

- [ ] **Step 4: Commit**

```bash
git add backend/main.py backend/voice.py backend/requirements.txt
git commit -m "feat: integrate local Whisper for speech-to-text"
```

### Task 5: Ruflo MCP Bridge Integration

**Files:**
- Modify: `backend/main.py`
- Create: `backend/ruflo_mcp.py`
- Modify: `backend/requirements.txt`

- [ ] **Step 1: Add `python-socketio` to `backend/requirements.txt`**

```
# ... (existing requirements)
python-socketio[client]==5.11.0
```

- [ ] **Step 2: Create `backend/ruflo_mcp.py` for MCP interaction**

```python
import socketio
import asyncio
import json

class RufloMCPClient:
    def __init__(self, mcp_url="http://localhost:9000"): # Default MCP URL
        self.sio = socketio.AsyncClient()
        self.mcp_url = mcp_url
        self.connected = False
        self.response_queue = asyncio.Queue()

        @self.sio.event
        async def connect():
            print("Connected to Ruflo MCP!")
            self.connected = True

        @self.sio.event
        async def disconnect():
            print("Disconnected from Ruflo MCP.")
            self.connected = False

        @self.sio.event
        async def message(data):
            # Handle messages from MCP (e.g., agent status updates, task results)
            print(f"Message from MCP: {data}")
            await self.response_queue.put(data)

    async def connect_to_mcp(self):
        try:
            await self.sio.connect(self.mcp_url)
            # await self.sio.wait() # Keep connection alive
        except Exception as e:
            print(f"Could not connect to MCP: {e}")
            self.connected = False

    async def send_command(self, command: str, args: dict = None):
        if not self.connected:
            await self.connect_to_mcp() # Attempt to reconnect
            if not self.connected:
                print("Not connected to MCP. Command not sent.")
                return None

        message_data = {"command": command, "args": args if args else {}}
        await self.sio.emit("command", json.dumps(message_data))
        print(f"Sent command to MCP: {command} with args {args}")
        # Wait for a response, or return immediately if it's a fire-and-forget
        try:
            # This is a simplified approach. For real integration, you'd correlate responses
            response = await asyncio.wait_for(self.response_queue.get(), timeout=10)
            return response
        except asyncio.TimeoutError:
            print(f"No response from MCP for command '{command}' within timeout.")
            return {"status": "timeout", "command": command}

ruflo_mcp_client = RufloMCPClient()
```

- [ ] **Step 3: Modify `backend/main.py` to initialize MCP client and expose an endpoint**

```python
# ... (existing imports)
from .ruflo_mcp import ruflo_mcp_client
# ... (existing app setup)

@app.on_event("startup")
async def startup_event():
    global voice_manager
    voice_manager = VoiceManager(elevenlabs_api_key=settings.ELEVENLABS_API_KEY)
    asyncio.create_task(ruflo_mcp_client.connect_to_mcp()) # Connect to MCP in background

# ... (add new endpoint to send commands to MCP)
@app.post("/mcp_command")
async def send_mcp_command(command: str, args: dict = None):
    response = await ruflo_mcp_client.send_command(command, args)
    return {"status": "command sent", "response": response}

# ... (add WebSocket endpoint to stream Ruflo MCP updates)
@app.websocket("/ws/ruflo")
async def websocket_ruflo_feed(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Here, you would ideally listen to ruflo_mcp_client's response_queue
            # and forward messages to this websocket.
            # For now, this is a placeholder.
            data = await websocket.receive_text()
            await manager.send_personal_message(f"Received on Ruflo WS: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("Ruflo WS client disconnected")
```

- [ ] **Step 4: Test MCP integration (requires a running MCP server)**

Run the FastAPI app. Ensure your Ruflo MCP server is running (typically `npx @claude-flow/cli@latest mcp start`). Make a POST request to `http://localhost:8766/mcp_command` with `command="agent_list"` and `args={}`. Verify you get a response. Also, try connecting to `ws://localhost:8766/ws/ruflo` and see if any messages are broadcasted (you'll need to manually integrate `ruflo_mcp_client.response_queue` with `manager.broadcast` for full functionality).

- [ ] **Step 5: Commit**

```bash
git add backend/main.py backend/ruflo_mcp.py backend/requirements.txt
git commit -m "feat: integrate Ruflo MCP client for agent ecosystem control"
```

### Task 6: React Native Project Setup and Navigation

**Files:**
- Create: `mobile/` directory
- Create: `mobile/package.json`
- Create: `mobile/App.js`
- Create: `mobile/src/screens/DashboardScreen.js`
- Create: `mobile/src/navigation/AppNavigator.js`
- Create: `mobile/src/context/AgentContext.js`
- Create: `mobile/src/constants/Colors.js`

- [ ] **Step 1: Initialize React Native project with Expo**

```bash
mkdir mobile
cd mobile
npx create-expo-app .
# Follow prompts: choose "Blank (TypeScript)" or "Blank (JavaScript)"
# Then install dependencies for navigation
npm install @react-navigation/native @react-navigation/native-stack react-native-screens react-native-safe-area-context
```

- [ ] **Step 2: Create `mobile/src/screens/DashboardScreen.js`**

```javascript
import React from 'react';
import { View, Text, StyleSheet } from 'react-native';

const DashboardScreen = () => {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>RUP Commander Dashboard</Text>
      {/* Placeholder for agent health, pending approvals, active tasks */}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#f0f2f5', // Light background
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
  },
});

export default DashboardScreen;
```

- [ ] **Step 3: Create `mobile/src/navigation/AppNavigator.js`**

```javascript
import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import DashboardScreen from '../screens/DashboardScreen';
// Import other screens as they are created

const Stack = createNativeStackNavigator();

const AppNavigator = () => {
  return (
    <NavigationContainer>
      <Stack.Navigator initialRouteName="Dashboard">
        <Stack.Screen name="Dashboard" component={DashboardScreen} options={{ title: 'Dashboard' }} />
        {/* Add other screens here */}
      </Stack.Navigator>
    </NavigationContainer>
  );
};

export default AppNavigator;
```

- [ ] **Step 4: Modify `mobile/App.js` to use the navigator**

```javascript
import React from 'react';
import AppNavigator from './src/navigation/AppNavigator';

export default function App() {
  return <AppNavigator />;
}
```

- [ ] **Step 5: Create `mobile/src/context/AgentContext.js` (placeholder for global state)**

```javascript
import React, { createContext, useContext, useReducer } from 'react';

const AgentContext = createContext();

const initialState = {
  agents: [],
  tasks: [],
  buildLogs: [],
  // ... other global state for RUP Commander
};

const agentReducer = (state, action) => {
  switch (action.type) {
    case 'SET_AGENTS':
      return { ...state, agents: action.payload };
    case 'SET_TASKS':
      return { ...state, tasks: action.payload };
    case 'ADD_BUILD_LOG':
      return { ...state, buildLogs: [...state.buildLogs, action.payload] };
    default:
      return state;
  }
};

export const AgentProvider = ({ children }) => {
  const [state, dispatch] = useReducer(agentReducer, initialState);

  return (
    <AgentContext.Provider value={{ state, dispatch }}>
      {children}
    </AgentContext.Provider>
  );
};

export const useAgent = () => {
  return useContext(AgentContext);
};
```

- [ ] **Step 6: Create `mobile/src/constants/Colors.js` for UI theming**

```javascript
export default {
    primary: '#6200EE',
    accent: '#03DAC6',
    background: '#f0f2f5',
    text: '#333',
    lightGray: '#ccc',
    darkGray: '#666',
    white: '#fff',
    black: '#000',
};
```

- [ ] **Step 7: Run React Native app**

```bash
cd mobile
npm start
# Then press 'a' to run on Android emulator/device or 'i' for iOS simulator.
```
Expected: The Expo app launches with the "RUP Commander Dashboard" screen.

- [ ] **Step 8: Commit**

```bash
git add mobile/
git commit -m "feat: initialize React Native project with navigation and basic dashboard"
```

### Task 7: Integrate React Native with FastAPI Backend (HTTP & WebSockets)

**Files:**
- Modify: `mobile/src/context/AgentContext.js`
- Create: `mobile/src/api/ruflocommander.js`
- Modify: `mobile/src/screens/DashboardScreen.js`
- Create: `mobile/src/hooks/useWebSocket.js`

- [ ] **Step 1: Create `mobile/src/api/ruflocommander.js` for API calls**

```javascript
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8766'; // Replace with your backend URL when deployed

const rufloCommanderApi = axios.create({
  baseURL: API_BASE_URL,
});

export const getAgents = async () => {
  try {
    const response = await rufloCommanderApi.get('/agents/');
    return response.data;
  } catch (error) {
    console.error('Error fetching agents:', error);
    throw error;
  }
};

export const getTasks = async () => {
  try {
    const response = await rufloCommanderApi.get('/tasks/');
    return response.data;
  } catch (error) {
    console.error('Error fetching tasks:', error);
    throw error;
  }
};

export const sendMcpCommand = async (command, args = {}) => {
  try {
    const response = await rufloCommanderApi.post('/mcp_command', null, {
      params: { command, args: JSON.stringify(args) },
    });
    return response.data;
  } catch (error) {
    console.error('Error sending MCP command:', error);
    throw error;
  }
};

export default rufloCommanderApi;
```

- [ ] **Step 2: Create `mobile/src/hooks/useWebSocket.js` for WebSocket connection**

```javascript
import { useEffect, useRef, useState, useCallback } from 'react';
import { Platform } from 'react-native';

const WS_BASE_URL = Platform.OS === 'android' ? 'ws://10.0.2.2:8766' : 'ws://localhost:8766'; // Android emulator specific IP

const useWebSocket = (path, onMessageCallback) => {
  const ws = useRef(null);
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState(null);

  const connect = useCallback(() => {
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      return;
    }
    ws.current = new WebSocket(`${WS_BASE_URL}${path}`);

    ws.current.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };

    ws.current.onmessage = (event) => {
      console.log('WebSocket message received:', event.data);
      setLastMessage(event.data);
      if (onMessageCallback) {
        onMessageCallback(event.data);
      }
    };

    ws.current.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    ws.current.onclose = (event) => {
      console.log('WebSocket disconnected:', event.code, event.reason);
      setIsConnected(false);
      // Attempt to reconnect after a delay
      setTimeout(connect, 3000);
    };
  }, [path, onMessageCallback]);

  const sendMessage = useCallback((message) => {
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(message);
    } else {
      console.warn('WebSocket not open. Message not sent.');
    }
  }, []);

  useEffect(() => {
    connect();
    return () => {
      ws.current?.close();
    };
  }, [connect]);

  return { isConnected, lastMessage, sendMessage };
};

export default useWebSocket;
```
*(NOTE: `10.0.2.2` is the special IP for Android emulator to access the host machine. For iOS simulator, `localhost` works.)*

- [ ] **Step 3: Modify `mobile/src/context/AgentContext.js` to integrate with API and WebSockets**

```javascript
import React, { createContext, useContext, useReducer, useEffect } from 'react';
import { getAgents, getTasks } from '../api/ruflocommander';
import useWebSocket from '../hooks/useWebSocket';

const AgentContext = createContext();

const initialState = {
  agents: [],
  tasks: [],
  buildLogs: [],
  // ... other global state for RUP Commander
};

const agentReducer = (state, action) => {
  switch (action.type) {
    case 'SET_AGENTS':
      return { ...state, agents: action.payload };
    case 'SET_TASKS':
      return { ...state, tasks: action.payload };
    case 'ADD_BUILD_LOG':
      return { ...state, buildLogs: [...state.buildLogs, action.payload] };
    case 'ADD_AGENT_UPDATE':
        // Find agent and update, or add if new
        const existingAgentIndex = state.agents.findIndex(a => a.id === action.payload.id);
        if (existingAgentIndex !== -1) {
            const updatedAgents = [...state.agents];
            updatedAgents[existingAgentIndex] = { ...updatedAgents[existingAgentIndex], ...action.payload };
            return { ...state, agents: updatedAgents };
        }
        return { ...state, agents: [...state.agents, action.payload] };
    default:
      return state;
  }
};

export const AgentProvider = ({ children }) => {
  const [state, dispatch] = useReducer(agentReducer, initialState);

  // Fetch initial data
  useEffect(() => {
    const fetchData = async () => {
      try {
        const agentsData = await getAgents();
        dispatch({ type: 'SET_AGENTS', payload: agentsData });
        const tasksData = await getTasks();
        dispatch({ type: 'SET_TASKS', payload: tasksData });
      } catch (error) {
        console.error('Failed to fetch initial data:', error);
      }
    };
    fetchData();
  }, []);

  // WebSocket for live agent feed
  const handleAgentWsMessage = (message) => {
    try {
      const data = JSON.parse(message);
      if (data.type === 'agent_update') {
        dispatch({ type: 'ADD_AGENT_UPDATE', payload: data.payload });
      } else if (data.type === 'build_log') {
        dispatch({ type: 'ADD_BUILD_LOG', payload: data.payload });
      }
      // Handle other real-time updates as needed
    } catch (error) {
      console.error('Error parsing WebSocket message:', error);
    }
  };

  const { isConnected: isAgentWsConnected } = useWebSocket('/ws', handleAgentWsMessage);
  const { isConnected: isRufloWsConnected } = useWebSocket('/ws/ruflo', handleAgentWsMessage); // Assuming Ruflo MCP also sends updates to this WS

  // You might want to expose sendMessage from useWebSocket if the context needs to send messages
  // For now, it's handled internally or through specific screen components.

  return (
    <AgentContext.Provider value={{ state, dispatch, isAgentWsConnected, isRufloWsConnected }}>
      {children}
    </AgentContext.Provider>
  );
};

export const useAgent = () => {
  return useContext(AgentContext);
};
```

- [ ] **Step 4: Wrap `AppNavigator` with `AgentProvider` in `mobile/App.js`**

```javascript
import React from 'react';
import AppNavigator from './src/navigation/AppNavigator';
import { AgentProvider } from './src/context/AgentContext';

export default function App() {
  return (
    <AgentProvider>
      <AppNavigator />
    </AgentProvider>
  );
}
```

- [ ] **Step 5: Modify `mobile/src/screens/DashboardScreen.js` to display agent/task data**

```javascript
import React, { useEffect } from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useAgent } from '../context/AgentContext';
import Colors from '../constants/Colors'; // Import Colors

const DashboardScreen = () => {
  const { state, isAgentWsConnected, isRufloWsConnected } = useAgent();

  const renderAgentItem = ({ item }) => (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>{item.name}</Text>
      <Text>Status: {item.status}</Text>
      <Text>Health: {item.health}</Text>
    </View>
  );

  const renderTaskItem = ({ item }) => (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>{item.description}</Text>
      <Text>Status: {item.status}</Text>
      <Text>Assigned To: {item.assigned_to}</Text>
    </View>
  );

  return (
    <View style={styles.container}>
      <Text style={styles.title}>RUP Commander Dashboard</Text>
      <Text>Agent WS Connected: {isAgentWsConnected ? 'Yes' : 'No'}</Text>
      <Text>Ruflo WS Connected: {isRufloWsConnected ? 'Yes' : 'No'}</Text>

      <Text style={styles.sectionTitle}>Active Agents</Text>
      <FlatList
        data={state.agents}
        renderItem={renderAgentItem}
        keyExtractor={item => item.id}
        horizontal
        showsHorizontalScrollIndicator={false}
      />

      <Text style={styles.sectionTitle}>Pending Tasks</Text>
      <FlatList
        data={state.tasks.filter(task => task.status !== 'completed')}
        renderItem={renderTaskItem}
        keyExtractor={item => item.id}
      />

      {/* Placeholder for other dashboard elements */}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: Colors.background,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    marginBottom: 20,
    color: Colors.text,
    textAlign: 'center',
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    marginTop: 20,
    marginBottom: 10,
    color: Colors.text,
  },
  card: {
    backgroundColor: Colors.white,
    padding: 15,
    borderRadius: 8,
    marginRight: 10,
    marginBottom: 10,
    shadowColor: Colors.black,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  cardTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 5,
  },
});

export default DashboardScreen;
```

- [ ] **Step 6: Test React Native app with running FastAPI backend**

Ensure your FastAPI backend is running (from Task 1, Step 9). Run the React Native app. Verify that agents and tasks data are fetched and displayed on the dashboard, and that the WebSocket connection statuses are 'Yes'. You can use the backend `/agents` and `/tasks` endpoints to populate some dummy data for testing.

- [ ] **Step 7: Commit**

```bash
git add mobile/
git commit -m "feat: integrate React Native frontend with FastAPI backend (HTTP & WebSockets)"
```

### Task 8: Mobile UI Screens - Agents, Tasks, Approvals, Build Monitor, Chat, Command

**Files:**
- Create: `mobile/src/screens/AgentsScreen.js`
- Create: `mobile/src/screens/TasksScreen.js`
- Create: `mobile/src/screens/ApprovalsScreen.js`
- Create: `mobile/src/screens/BuildMonitorScreen.js`
- Create: `mobile/src/screens/ChatScreen.js`
- Create: `mobile/src/screens/CommandScreen.js`
- Modify: `mobile/src/navigation/AppNavigator.js`
- Modify: `mobile/App.js` (for voice input dependencies)
- Modify: `mobile/package.json` (for voice input dependencies)

- [ ] **Step 1: Install voice input dependencies in `mobile/`**

```bash
cd mobile
# For audio recording. Expo-specific packages:
expo install expo-av
```

- [ ] **Step 2: Create `mobile/src/screens/AgentsScreen.js`**

```javascript
import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useAgent } from '../context/AgentContext';
import Colors from '../constants/Colors';

const AgentsScreen = () => {
  const { state } = useAgent();

  const renderAgentItem = ({ item }) => (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>{item.name}</Text>
      <Text>ID: {item.id}</Text>
      <Text>Status: {item.status}</Text>
      <Text>Health: {item.health}%</Text>
      <Text>Last Update: {new Date(item.last_update).toLocaleTimeString()}</Text>
    </View>
  );

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Active Agents</Text>
      <FlatList
        data={state.agents}
        renderItem={renderAgentItem}
        keyExtractor={item => item.id}
        ListEmptyComponent={<Text style={styles.emptyText}>No agents active.</Text>}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: Colors.background,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 20,
    color: Colors.text,
  },
  card: {
    backgroundColor: Colors.white,
    padding: 15,
    borderRadius: 8,
    marginBottom: 10,
    shadowColor: Colors.black,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 5,
    color: Colors.primary,
  },
  emptyText: {
    textAlign: 'center',
    marginTop: 50,
    fontSize: 16,
    color: Colors.darkGray,
  },
});

export default AgentsScreen;
```

- [ ] **Step 3: Create `mobile/src/screens/TasksScreen.js`**

```javascript
import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useAgent } from '../context/AgentContext';
import Colors from '../constants/Colors';

const TasksScreen = () => {
  const { state } = useAgent();

  const renderTaskItem = ({ item }) => (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>{item.description}</Text>
      <Text>ID: {item.id}</Text>
      <Text>Agent ID: {item.agent_id}</Text>
      <Text>Status: {item.status}</Text>
      <Text>Priority: {item.priority}</Text>
      <Text>Assigned To: {item.assigned_to}</Text>
      <Text>Last Update: {new Date(item.last_update).toLocaleTimeString()}</Text>
    </View>
  );

  return (
    <View style={styles.container}>
      <Text style={styles.title}>All Tasks</Text>
      <FlatList
        data={state.tasks}
        renderItem={renderTaskItem}
        keyExtractor={item => item.id}
        ListEmptyComponent={<Text style={styles.emptyText}>No tasks found.</Text>}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: Colors.background,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 20,
    color: Colors.text,
  },
  card: {
    backgroundColor: Colors.white,
    padding: 15,
    borderRadius: 8,
    marginBottom: 10,
    shadowColor: Colors.black,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 5,
    color: Colors.primary,
  },
  emptyText: {
    textAlign: 'center',
    marginTop: 50,
    fontSize: 16,
    color: Colors.darkGray,
  },
});

export default TasksScreen;
```

- [ ] **Step 4: Create `mobile/src/screens/ApprovalsScreen.js` (with swipe functionality placeholder)**

```javascript
import React, { useState } from 'react';
import { View, Text, StyleSheet, Button, Animated } from 'react-native';
import { useAgent } from '../context/AgentContext';
import Colors from '../constants/Colors';
import { PanGestureHandler, State } from 'react-native-gesture-handler';

const ApprovalsScreen = () => {
  const { state } = useAgent();
  const [pendingApprovals, setPendingApprovals] = useState([
    { id: '1', type: 'Task Completion', description: 'Agent Coder finished implementing user auth.' },
    { id: '2', type: 'Plan Approval', description: 'Review the plan for the new payment gateway.' },
  ]); // Placeholder for actual approvals from backend

  const translateX = useRef(new Animated.Value(0)).current;

  const onGestureEvent = Animated.event(
    [{ nativeEvent: { translationX: translateX } }],
    { useNativeDriver: true }
  );

  const onHandlerStateChange = ({ nativeEvent }) => {
    if (nativeEvent.state === State.END) {
      if (nativeEvent.translationX > 100) {
        // Swiped right - Approve
        console.log('Approved:', pendingApprovals[0].id);
        // Call backend API to approve
        setPendingApprovals(prev => prev.slice(1));
      } else if (nativeEvent.translationX < -100) {
        // Swiped left - Reject
        console.log('Rejected:', pendingApprovals[0].id);
        // Call backend API to reject
        setPendingApprovals(prev => prev.slice(1));
      }
      Animated.spring(translateX, {
        toValue: 0,
        useNativeDriver: true,
      }).start();
    }
  };

  if (pendingApprovals.length === 0) {
    return (
      <View style={styles.emptyContainer}>
        <Text style={styles.emptyText}>No pending approvals.</Text>
      </View>
    );
  }

  const firstApproval = pendingApprovals[0];

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Pending Approvals</Text>
      <PanGestureHandler
        onGestureEvent={onGestureEvent}
        onHandlerStateChange={onHandlerStateChange}
      >
        <Animated.View style={[styles.card, { transform: [{ translateX }] }]}>
          <Text style={styles.cardTitle}>{firstApproval.type}</Text>
          <Text>{firstApproval.description}</Text>
          <View style={styles.swipeHintContainer}>
            <Text style={styles.swipeHintLeft}>Reject</Text>
            <Text style={styles.swipeHintRight}>Approve</Text>
          </View>
        </Animated.View>
      </PanGestureHandler>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: Colors.background,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: Colors.background,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 30,
    color: Colors.text,
  },
  card: {
    width: '90%',
    backgroundColor: Colors.white,
    padding: 20,
    borderRadius: 10,
    shadowColor: Colors.black,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1,
    shadowRadius: 6,
    elevation: 5,
    justifyContent: 'center',
    alignItems: 'center',
  },
  cardTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    marginBottom: 10,
    color: Colors.primary,
  },
  swipeHintContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    width: '100%',
    marginTop: 20,
  },
  swipeHintLeft: {
    color: 'red',
    fontWeight: 'bold',
  },
  swipeHintRight: {
    color: 'green',
    fontWeight: 'bold',
  },
  emptyText: {
    fontSize: 18,
    color: Colors.darkGray,
  },
});

export default ApprovalsScreen;
```
*(NOTE: Requires `react-native-gesture-handler` installation. Add `import { useRef } from 'react';` to the top)*

- [ ] **Step 5: Create `mobile/src/screens/BuildMonitorScreen.js`**

```javascript
import React from 'react';
import { View, Text, StyleSheet, ScrollView } from 'react-native';
import { useAgent } from '../context/AgentContext';
import Colors from '../constants/Colors';

const BuildMonitorScreen = () => {
  const { state } = useAgent();

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Live Build Monitor</Text>
      <ScrollView style={styles.logContainer}>
        {state.buildLogs.length === 0 ? (
          <Text style={styles.emptyText}>No build logs yet.</Text>
        ) : (
          state.buildLogs.map((log, index) => (
            <Text key={index} style={styles.logLine}>{log}</Text>
          ))
        )}
      </ScrollView>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: Colors.background,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 20,
    color: Colors.text,
  },
  logContainer: {
    flex: 1,
    backgroundColor: Colors.black,
    borderRadius: 8,
    padding: 10,
  },
  logLine: {
    fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace', // Monospace font
    fontSize: 12,
    color: Colors.white,
  },
  emptyText: {
    color: Colors.lightGray,
    textAlign: 'center',
    marginTop: 50,
  },
});

export default BuildMonitorScreen;
```

- [ ] **Step 6: Create `mobile/src/screens/ChatScreen.js`**

```javascript
import React, { useState, useEffect } from 'react';
import { View, Text, TextInput, Button, StyleSheet, ScrollView, Platform, ActivityIndicator } from 'react-native';
import { Audio } from 'expo-av';
import { useAgent } from '../context/AgentContext';
import Colors from '../constants/Colors';
import { Buffer } from 'buffer'; // Required for base64 encoding/decoding

// Global buffer for react-native-sound workaround
global.Buffer = global.Buffer || Buffer;
import Sound from 'react-native-sound';

const ChatScreen = () => {
  const { state, sendMessage: sendWsMessage } = useAgent(); // Assuming AgentContext provides sendMessage for main WS
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [recording, setRecording] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [isSendingAudio, setIsSendingAudio] = useState(false);

  const sendMessage = async (text, isVoice = false) => {
    setMessages(prev => [...prev, { id: Date.now().toString(), text, sender: 'user', isVoice }]);
    setInputText('');

    // Send to backend via WebSocket for RUP processing
    // Backend will then handle TTS and send back audio
    sendWsMessage(JSON.stringify({ type: 'chat_message', text, isVoice }));
  };

  const startRecording = async () => {
    try {
      console.log('Requesting permissions..');
      await Audio.requestPermissionsAsync();
      await Audio.setAudioModeAsync({
        allowsRecordingIOS: true,
        playsInSilentModeIOS: true,
      });

      console.log('Starting recording..');
      const { recording } = await Audio.Recording.createAsync(
        Audio.RecordingOptionsPresets.HIGH_QUALITY
      );
      setRecording(recording);
      setIsRecording(true);
      console.log('Recording started');
    } catch (err) {
      console.error('Failed to start recording', err);
    }
  };

  const stopRecording = async () => {
    console.log('Stopping recording..');
    setIsRecording(false);
    await recording.stopAndUnloadAsync();
    const uri = recording.getURI();
    console.log('Recording stopped and stored at', uri);

    setIsSendingAudio(true);
    try {
      const audioBlob = await fetch(uri).then(r => r.blob());
      const formData = new FormData();
      formData.append('audio_file', audioBlob, 'recording.wav');

      const response = await fetch('http://localhost:8766/transcribe', {
        method: 'POST',
        body: formData,
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      const data = await response.json();
      console.log('Transcription:', data.text);
      sendMessage(data.text, true); // Send transcribed text as a voice message

      // Trigger RUP to speak back
      const speakResponse = await fetch('http://localhost:8766/speak', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: data.text }), // For now, echoing the transcribed text
      });

      const audioBlobFromElevenLabs = await speakResponse.blob();
      const reader = new FileReader();
      reader.readAsDataURL(audioBlobFromElevenLabs);
      reader.onloadend = () => {
        const base64data = reader.result.split(',')[1];
        playAudio(base64data);
      };

    } catch (error) {
      console.error('Error during audio processing:', error);
    } finally {
      setIsSendingAudio(false);
      setRecording(null);
    }
  };

  const playAudio = (base64Audio) => {
    setIsPlayingAudio(true);
    const sound = new Sound(`data:audio/mpeg;base64,${base64Audio}`, '', (error) => {
      if (error) {
        console.error('Failed to load the sound', error);
        setIsPlayingAudio(false);
        return;
      }
      sound.play((success) => {
        if (success) {
          console.log('Successfully finished playing');
        } else {
          console.log('Playback failed due to audio decoding errors');
        }
        sound.release();
        setIsPlayingAudio(false);
      });
    });
  };

  return (
    <View style={styles.container}>
      <ScrollView style={styles.messageList}>
        {messages.map((msg) => (
          <View key={msg.id} style={[
            styles.messageBubble,
            msg.sender === 'user' ? styles.userBubble : styles.rupBubble
          ]}>
            <Text style={msg.sender === 'user' ? styles.userText : styles.rupText}>
              {msg.text} {msg.isVoice && '(Voice)'}
            </Text>
          </View>
        ))}
        {(isRecording || isSendingAudio || isPlayingAudio) && (
            <ActivityIndicator size="small" color={Colors.primary} style={{ marginTop: 10 }} />
        )}
      </ScrollView>
      <View style={styles.inputContainer}>
        <TextInput
          style={styles.textInput}
          value={inputText}
          onChangeText={setInputText}
          placeholder="Type a message or hold for voice..."
        />
        <Button title="Send" onPress={() => sendMessage(inputText)} disabled={inputText.trim().length === 0} />
        {isRecording ? (
          <Button title="Stop" onPress={stopRecording} color="red" />
        ) : (
          <Button title="Record" onPress={startRecording} color={Colors.primary} disabled={isPlayingAudio || isSendingAudio} />
        )}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  messageList: {
    flex: 1,
    padding: 10,
  },
  messageBubble: {
    borderRadius: 15,
    paddingVertical: 10,
    paddingHorizontal: 15,
    marginBottom: 10,
    maxWidth: '80%',
  },
  userBubble: {
    alignSelf: 'flex-end',
    backgroundColor: Colors.primary,
  },
  rupBubble: {
    alignSelf: 'flex-start',
    backgroundColor: Colors.lightGray,
  },
  userText: {
    color: Colors.white,
  },
  rupText: {
    color: Colors.black,
  },
  inputContainer: {
    flexDirection: 'row',
    padding: 10,
    borderTopWidth: 1,
    borderTopColor: Colors.lightGray,
    backgroundColor: Colors.white,
    alignItems: 'center',
  },
  textInput: {
    flex: 1,
    borderWidth: 1,
    borderColor: Colors.lightGray,
    borderRadius: 20,
    paddingHorizontal: 15,
    paddingVertical: 8,
    marginRight: 10,
  },
});

export default ChatScreen;
```
*(NOTE: `global.Buffer` workaround is for `react-native-sound` with base64 audio. Remember to link `react-native-sound` if using older React Native versions, for Expo it should be handled. Also, for Android emulator to connect to host backend, use `ws://10.0.2.2:8766` and `http://10.0.2.2:8766` for URLs in `useWebSocket` and `ruflocommander.js` respectively. For iOS simulator, `localhost` is fine. Add `import { useRef } from 'react';` to the top.)*

- [ ] **Step 7: Create `mobile/src/screens/CommandScreen.js`**

```javascript
import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Alert } from 'react-native';
import { sendMcpCommand } from '../api/ruflocommander';
import Colors from '../constants/Colors';

const CommandScreen = () => {
  const handleCommand = async (command, args = {}) => {
    try {
      const response = await sendMcpCommand(command, args);
      Alert.alert("Command Sent", `Response: ${JSON.stringify(response)}`);
    } catch (error) {
      Alert.alert("Error", `Failed to send command: ${error.message}`);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>One-Tap Commands</Text>
      <TouchableOpacity style={styles.commandButton} onPress={() => handleCommand('agent_list')}>
        <Text style={styles.buttonText}>List Agents</Text>
      </TouchableOpacity>
      <TouchableOpacity style={styles.commandButton} onPress={() => handleCommand('task_list')}>
        <Text style={styles.buttonText}>List Tasks</Text>
      </TouchableOpacity>
      <TouchableOpacity style={styles.commandButton} onPress={() => Alert.alert("Coming Soon", "Spawn Agent functionality will be added here.")}>
        <Text style={styles.buttonText}>Spawn Agent</Text>
      </TouchableOpacity>
      {/* Add more common commands here */}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: Colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 30,
    color: Colors.text,
  },
  commandButton: {
    backgroundColor: Colors.primary,
    paddingVertical: 15,
    paddingHorizontal: 30,
    borderRadius: 10,
    marginBottom: 15,
    width: '80%',
    alignItems: 'center',
  },
  buttonText: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: 'bold',
  },
});

export default CommandScreen;
```

- [ ] **Step 8: Update `mobile/src/navigation/AppNavigator.js` to include new screens**

```javascript
import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import DashboardScreen from '../screens/DashboardScreen';
import AgentsScreen from '../screens/AgentsScreen';
import TasksScreen from '../screens/TasksScreen';
import ApprovalsScreen from '../screens/ApprovalsScreen';
import BuildMonitorScreen from '../screens/BuildMonitorScreen';
import ChatScreen from '../screens/ChatScreen';
import CommandScreen from '../screens/CommandScreen';

const Stack = createNativeStackNavigator();

const AppNavigator = () => {
  return (
    <NavigationContainer>
      <Stack.Navigator initialRouteName="Dashboard">
        <Stack.Screen name="Dashboard" component={DashboardScreen} options={{ title: 'Dashboard' }} />
        <Stack.Screen name="Agents" component={AgentsScreen} options={{ title: 'Agents' }} />
        <Stack.Screen name="Tasks" component={TasksScreen} options={{ title: 'Tasks' }} />
        <Stack.Screen name="Approvals" component={ApprovalsScreen} options={{ title: 'Approvals' }} />
        <Stack.Screen name="BuildMonitor" component={BuildMonitorScreen} options={{ title: 'Build Monitor' }} />
        <Stack.Screen name="Chat" component={ChatScreen} options={{ title: 'Chat with RUP' }} />
        <Stack.Screen name="Command" component={CommandScreen} options={{ title: 'Commands' }} />
      </Stack.Navigator>
    </NavigationContainer>
  );
};

export default AppNavigator;
```

- [ ] **Step 9: Test all new screens**

Run the React Native app. Navigate to each new screen and verify it renders correctly. Test the chat functionality (voice input, text input, RUP response audio playback). Test sending commands from the Command screen. Ensure the backend is running for full functionality.

- [ ] **Step 10: Commit**

```bash
git add mobile/
git commit -m "feat: implement all core UI screens for RUP Commander mobile app"
```

### Task 9: Systemd Service and Tailscale Integration for Backend

**Files:**
- Modify: `backend/systemd/ruflocommander.service`
- Create: `scripts/setup_backend_service.sh`
- Create: `scripts/enable_tailscale.sh`

- [ ] **Step 1: Modify `backend/systemd/ruflocommander.service` to add Tailscale and environment loading**

```
[Unit]
Description=RUP Commander FastAPI Backend
After=network.target tailscaled.service # Ensure Tailscale is up

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/RUP/backend
EnvironmentFile=/home/ubuntu/RUP/.env # Load environment variables from .env
ExecStart=/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8766
Restart=always
# You may need to add additional environment variables if your python virtual environment is not in the default path
Environment="PATH=/home/ubuntu/.nvm/versions/node/v20.11.0/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games:/snap/bin:/snap/bin"

[Install]
WantedBy=multi-user.target
```

- [ ] **Step 2: Create `scripts/setup_backend_service.sh`**

```bash
#!/bin/bash
echo "Setting up RUP Commander backend systemd service..."

# Copy service file
sudo cp /home/ubuntu/RUP/backend/systemd/ruflocommander.service /etc/systemd/system/

# Reload systemd, enable and start service
sudo systemctl daemon-reload
sudo systemctl enable ruflocommander.service
sudo systemctl start ruflocommander.service

echo "RUP Commander backend service setup complete. Status:"
sudo systemctl status ruflocommander.service --no-pager
```

- [ ] **Step 3: Create `scripts/enable_tailscale.sh`**

```bash
#!/bin/bash
echo "Enabling Tailscale for RUP Commander..."

# Install Tailscale if not present
if ! command -v tailscale &> /dev/null
then
    echo "Tailscale not found, installing..."
    curl -fsSL https://tailscale.com/install.sh | sh
fi

# Start Tailscale if not running and authenticate
sudo tailscale up --authkey=YOUR_TAILSCALE_AUTH_KEY_HERE # Replace with your actual auth key
# Or interactive login:
# sudo tailscale up

echo "Tailscale setup complete."
tailscale status
```
*(NOTE: Replace `YOUR_TAILSCALE_AUTH_KEY_HERE` with your actual Tailscale auth key, or comment out the line and use `sudo tailscale up` for interactive login.)*

- [ ] **Step 4: Execute setup scripts**

```bash
chmod +x scripts/setup_backend_service.sh scripts/enable_tailscale.sh
./scripts/setup_backend_service.sh
./scripts/enable_tailscale.sh
```
Expected: The backend service is running and enabled on systemd. Tailscale is installed, configured, and running. You should be able to access your FastAPI backend remotely via your Tailscale IP address.

- [ ] **Step 5: Commit**

```bash
git add backend/systemd/ruflocommander.service scripts/setup_backend_service.sh scripts/enable_tailscale.sh
git commit -m "feat: configure systemd service and Tailscale for backend deployment"
```

### Task 10: Final Review and Production Hardening

**Files:**
- Review all files for production readiness.
- Modify: `mobile/src/api/ruflocommander.js` (update API_BASE_URL)
- Modify: `mobile/src/hooks/useWebSocket.js` (update WS_BASE_URL)

- [ ] **Step 1: Review code for production standards**

Thoroughly review all code in `backend/` and `mobile/` for adherence to:
- Clean JSON on every endpoint
- SaaS ready architecture
- World class UI (mobile optimized, light, clean, professional)
- Security considerations (no hardcoded keys, input validation, CORS)
- Error handling

- [ ] **Step 2: Update mobile app API URLs for production**

Replace `http://localhost:8766` and `ws://localhost:8766` (and `ws://10.0.2.2:8766` for Android) with your actual deployed backend URL and WebSocket URL (e.g., your Tailscale IP or a public domain if exposed).

```javascript
// mobile/src/api/ruflocommander.js
const API_BASE_URL = 'http://YOUR_DEPLOYED_BACKEND_IP:8766'; // or https://yourdomain.com

// mobile/src/hooks/useWebSocket.js
const WS_BASE_URL = 'ws://YOUR_DEPLOYED_BACKEND_IP:8766'; // or wss://yourdomain.com
```

- [ ] **Step 3: Run security scan**

```bash
npx @claude-flow/cli@latest security scan /home/ubuntu/RUP/backend
```
Expected: No major security vulnerabilities detected.

- [ ] **Step 4: Run all tests (if any were added during development)**

```bash
# Example (if Python tests were added)
cd backend && pytest
# Example (if React Native tests were added)
cd mobile && npm test
```
Expected: All tests pass.

- [ ] **Step 5: Final Commit**

```bash
git add .
git commit -m "chore: final review and hardening for production deployment"
```
