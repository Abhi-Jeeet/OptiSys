from fastapi import FastAPI
from monitoring.system_monitor import get_system_stats

app = FastAPI()

@app.get("/")
def home():
    return {"message" : "OptiSys is Running"}

@app.get("/system")
def system():
    return get_system_stats()