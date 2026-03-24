from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import threading
import time
import asyncio
from monitoring.system_monitor import update_system_stats, get_cached_stats,get_system_stats

app = FastAPI()

# Allow frontend (Next.js on port 3000) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Background thread: updates cache every 1 second ---
def background_monitor():
    while True:
        update_system_stats()
        time.sleep(1)


@app.on_event("startup")
def start_background_task():
    thread = threading.Thread(target=background_monitor, daemon=True)
    thread.start()

# --- REST endpoints ---
@app.get("/")
def home():
    return {"message" : "OptiSys is Running"}

@app.get("/system")
def system():
    return get_cached_stats()

# --- WebSocket endpoint: pushes live data to frontend every second ---

@app.websocket("/ws")
async def websocket_live(websocket:WebSocket):
    await websocket.accept()
    try:
        while True:
            data =get_cached_stats()
            await websocket.send_json(data)
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass # client closed the tab — clean exit, no error
    except Exception:
        pass # any other disconnect (network drop etc.)