from fastapi import FastAPI
import threading
import time
from monitoring.system_monitor import update_system_stats, get_cached_stats,get_system_stats

app = FastAPI()

def background_monitor():
    while True:
        update_system_stats()
        time.sleep(1   )


@app.on_event("startup")
def start_background_task():
    thread = threading.Thread(target=background_monitor, daemon=True)
    thread.start()

@app.get("/")
def home():
    return {"message" : "OptiSys is Running"}

@app.get("/system")
def system():
    return get_cached_stats()

@app.get("/system-live")
def system():
    return get_cached_stats()