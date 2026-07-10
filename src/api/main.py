"""
FastAPI app that:
- Provides REST endpoints for current Eurotherm readings and setting SP
- Hosts a simple static dashboard (index.html)
- WebSocket /ws pushes real-time data every POLL_INTERVAL seconds
"""
import asyncio
import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pathlib import Path
from ..src.config import settings
from ..src.eurotherm import Eurotherm

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

app = FastAPI(title="ELAS - EuroCal Lab API")

# static folder (dashboard)
static_dir = Path(__file__).resolve().parents[1] / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# allow local dev origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# instantiate eurotherm wrapper
euro = Eurotherm(mode=settings.MODE, serial_port=settings.SERIAL_PORT, baudrate=settings.SERIAL_BAUDRATE, unit=settings.MODBUS_UNIT_ID)

@app.on_event("startup")
async def startup_event():
    # connect to device (blocking) — run in threadpool to avoid blocking event loop
    loop = asyncio.get_running_loop()
    try:
        await loop.run_in_executor(None, euro.connect)
        logger.info("Eurotherm connected (mode=%s)", settings.MODE)
    except Exception as e:
        logger.error("Failed to connect: %s", e)

@app.on_event("shutdown")
async def shutdown_event():
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, euro.close)

@app.get("/api/status")
async def status():
    return {"mode": settings.MODE, "poll_interval": settings.POLL_INTERVAL}

@app.get("/api/reading")
async def get_reading():
    loop = asyncio.get_running_loop()
    try:
        pv = await loop.run_in_executor(None, euro.read_pv)
        sp = await loop.run_in_executor(None, euro.read_sp)
        out = await loop.run_in_executor(None, euro.read_output)
        return {"pv": pv, "sp": sp, "output": bool(out)}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/set_sp")
async def set_sp(payload: dict):
    # expects {"sp": 45.0}
    sp = float(payload.get("sp"))
    loop = asyncio.get_running_loop()
    try:
        ok = await loop.run_in_executor(None, euro.write_sp, sp)
        return {"ok": bool(ok), "sp": sp}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

# Simple websocket manager to broadcast readings periodically
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active:
            self.active.remove(websocket)

    async def broadcast(self, message: dict):
        living = []
        for ws in list(self.active):
            try:
                await ws.send_json(message)
                living.append(ws)
            except Exception:
                try:
                    await ws.close()
                except:
                    pass
        self.active = living

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # keep connection alive; clients don't need to send data
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# background polling task
async def poll_and_broadcast():
    loop = asyncio.get_running_loop()
    while True:
        try:
            pv = await loop.run_in_executor(None, euro.read_pv)
            sp = await loop.run_in_executor(None, euro.read_sp)
            out = await loop.run_in_executor(None, euro.read_output)
            payload = {"pv": pv, "sp": sp, "output": bool(out), "ts": asyncio.get_event_loop().time()}
            await manager.broadcast(payload)
        except Exception as e:
            logger.error("Polling error: %s", e)
        await asyncio.sleep(settings.POLL_INTERVAL)

@app.on_event("startup")
async def start_poller():
    asyncio.create_task(poll_and_broadcast())

# serve dashboard index
@app.get("/")
async def index():
    index_file = static_dir / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<html><body>Dashboard not found</body></html>")

if __name__ == "__main__":
    uvicorn.run("src.api.main:app", host=settings.HOST, port=settings.PORT, reload=True)