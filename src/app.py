import asyncio
import json
import subprocess
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# ── Config ────────────────────────────────────────────────────────────────────
HISTORY_SIZE = 300  # 5 min at 1 s/sample
SENSORS = {"cpu": "Tctl", "m2": "Composite"}
TEMP_WARN = 85.0

# ── State ─────────────────────────────────────────────────────────────────────
readings: deque = deque(maxlen=HISTORY_SIZE)
clients: set[WebSocket] = set()
_bq: asyncio.Queue = asyncio.Queue()
_benchmark_running = False
_executor = ThreadPoolExecutor(max_workers=1)
_loop: asyncio.AbstractEventLoop | None = None


# ── Sensors ───────────────────────────────────────────────────────────────────
def read_sensor(pattern: str) -> float | None:
    try:
        raw = subprocess.check_output(
            f"sensors | grep '{pattern}' | awk '{{print $2}}'",
            shell=True, text=True, stderr=subprocess.DEVNULL,
        ).strip().split("\n")[0].replace("°C", "").replace("+", "")
        return round(float(raw), 1)
    except Exception:
        return None


def read_gpu_temp() -> float | None:
    try:
        raw = subprocess.check_output(
            "nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits",
            shell=True, text=True, stderr=subprocess.DEVNULL,
        ).strip().split("\n")[0]
        return round(float(raw), 1)
    except Exception:
        return None


# ── WebSocket helpers ─────────────────────────────────────────────────────────
async def broadcast(msg: dict) -> None:
    data = json.dumps(msg)
    dead: set[WebSocket] = set()
    for ws in clients:
        try:
            await ws.send_text(data)
        except Exception:
            dead.add(ws)
    clients.difference_update(dead)


# ── Background tasks ──────────────────────────────────────────────────────────
async def poll_sensors() -> None:
    while True:
        reading = {
            "type": "reading",
            "t": datetime.now().strftime("%H:%M:%S"),
            "cpu": read_sensor(SENSORS["cpu"]),
            "gpu": read_gpu_temp(),
            "m2": read_sensor(SENSORS["m2"]),
        }
        readings.append(reading)
        await broadcast(reading)
        await asyncio.sleep(1)


async def benchmark_broadcaster() -> None:
    while True:
        msg = await _bq.get()
        await broadcast(msg)


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    global _loop
    _loop = asyncio.get_running_loop()
    asyncio.create_task(poll_sensors())
    asyncio.create_task(benchmark_broadcaster())
    yield


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ── Routes ────────────────────────────────────────────────────────────────────
@app.get("/")
async def dashboard(request: Request):
    history = list(readings)
    last = history[-1] if history else {}
    return templates.TemplateResponse(request, "dashboard.html", {
        "history_json": json.dumps(history),
        "cpu": last.get("cpu"),
        "gpu": last.get("gpu"),
        "m2": last.get("m2"),
    })


@app.post("/benchmark/{name}")
async def start_benchmark(name: str):
    global _benchmark_running
    if _benchmark_running:
        return JSONResponse({"error": "already running"}, status_code=409)
    if name not in {"memory", "prime", "storage", "mnist", "all"}:
        return JSONResponse({"error": "unknown benchmark"}, status_code=400)

    _benchmark_running = True
    await broadcast({"type": "benchmark_start", "name": name})

    def progress(line: str) -> None:
        _loop.call_soon_threadsafe(_bq.put_nowait, {"type": "benchmark_log", "line": line})

    def run():
        global _benchmark_running
        try:
            import benchmarks
            fn = {"memory": benchmarks.run_memory, "prime": benchmarks.run_prime,
                  "storage": benchmarks.run_storage, "mnist": benchmarks.run_mnist,
                  "all": benchmarks.run_all}[name]
            fn(progress=progress)
        except Exception as e:
            progress(f"[error] {e}")
        finally:
            _benchmark_running = False
            _loop.call_soon_threadsafe(_bq.put_nowait, {"type": "benchmark_done"})

    asyncio.get_running_loop().run_in_executor(_executor, run)
    return {"started": name}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    await ws.send_text(json.dumps({"type": "history", "data": list(readings)}))
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        clients.discard(ws)
