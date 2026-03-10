from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import asyncio
import subprocess
import os
import sys
import signal
import time
import json
import csv as csv_module
from datetime import datetime
from pathlib import Path

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# STATE (same pattern as before, just extended)
# ─────────────────────────────────────────────

bot_process = None
bot_logs: list = []
bot_start_time: Optional[float] = None
bot_config: dict = {}
log_reader_task = None  # track agar tidak duplikat

LOG_LIMIT = 500


# ─────────────────────────────────────────────
# CONFIG MODEL
# ─────────────────────────────────────────────

class BotConfig(BaseModel):
    input: str = "hospitals.csv"
    output: str = "output.csv"
    workers: int = 3
    delay_min: float = 0.5
    delay_max: float = 1.2
    no_coords: bool = False
    visible: bool = False
    resume: bool = False
    proxies: Optional[str] = None
    retry: bool = False
    retry_captcha: bool = False
    min_fields: int = 5
    restart_every: int = 15


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def add_log(msg: str, level: str = "info"):
    entry = {
        "id": int(time.time() * 1000),
        "time": datetime.now().strftime("%H:%M:%S"),
        "type": level,
        "msg": msg,
    }
    bot_logs.append(entry)
    if len(bot_logs) > LOG_LIMIT:
        bot_logs.pop(0)


def classify_log(line: str) -> str:
    l = line.lower()
    if any(k in l for k in ["error", "❌", "fatal", "exception", "traceback"]):
        return "error"
    if any(k in l for k in ["warning", "⚠", "captcha", "timeout", "retry", "rate limit"]):
        return "warning"
    if any(k in l for k in ["berhasil", "scraped", "✅", "selesai", "done", "success", "loaded"]):
        return "success"
    return "info"


def get_scraped_count() -> int:
    output_file = bot_config.get("output", "output.csv")
    path = Path(__file__).parent / output_file
    if not path.exists():
        return 0
    try:
        with open(path, encoding="utf-8-sig") as f:
            return sum(1 for _ in csv_module.DictReader(f))
    except Exception:
        return 0


def get_total_input() -> int:
    input_file = bot_config.get("input", "hospitals.csv")
    path = Path(__file__).parent / input_file
    if not path.exists():
        return 0
    try:
        with open(path, encoding="utf-8-sig") as f:
            return sum(1 for _ in csv_module.DictReader(f))
    except Exception:
        return 0


import re as _re
_ANSI = _re.compile(r"\[[0-9;]*m")

def strip_ansi(s: str) -> str:
    return _ANSI.sub("", s).strip()

async def read_process_output(proc: subprocess.Popen):
    """Read stdout+stderr from bot and push to bot_logs"""
    loop = asyncio.get_event_loop()

    async def read_stream(stream):
        while True:
            line = await loop.run_in_executor(None, stream.readline)
            if not line:
                break
            text = strip_ansi(line.decode("utf-8", errors="replace"))
            if text:
                add_log(text, classify_log(text))

    await asyncio.gather(
        read_stream(proc.stdout),
        read_stream(proc.stderr),
    )

    code = proc.wait()
    if code == 0:
        add_log("✅ Bot selesai dengan sukses.", "success")
    elif code in (-15, 1):
        add_log("⏹️ Bot dihentikan oleh user.", "warning")
    else:
        add_log(f"❌ Bot berhenti dengan exit code {code}.", "error")


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "API running"}


@app.post("/start")
async def start_bot(config: BotConfig = BotConfig()):
    global bot_process, bot_logs, bot_start_time, bot_config, log_reader_task

    # If already running, return early (same behavior as before)
    if bot_process is not None and bot_process.poll() is None:
        return {"status": "already running"}

    # Build command (mirrors your original, now dynamic)
    cmd = [
        sys.executable, "main.py",
        "--input",   config.input,
        "--output",  config.output,
        "--workers", str(config.workers),
        "--delay-min", str(config.delay_min),
        "--delay-max", str(config.delay_max),
        "--restart-every", str(config.restart_every),
    ]

    if config.no_coords:     cmd.append("--no-coords")
    if config.visible:       cmd.append("--visible")
    if config.resume:        cmd.append("--resume")
    if config.proxies:       cmd += ["--proxies", config.proxies]
    if config.retry:         cmd += ["--Retry", "--min-fields", str(config.min_fields)]
    if config.retry_captcha: cmd.append("--retry-captcha")

    try:
        # Set UTF-8 encoding untuk fix emoji error di Windows
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        env['PYTHONUTF8'] = '1'

        bot_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=os.path.dirname(__file__),
            env=env,
        )
    except Exception as e:
        return {"error": str(e)}

    bot_logs = []
    bot_start_time = time.time()
    bot_config = config.dict()

    add_log(f"🚀 Bot dimulai — PID: {bot_process.pid}", "success")
    add_log(f"📋 Command: {' '.join(cmd)}", "info")

    # Pastikan hanya ada 1 reader task
    if log_reader_task is None or log_reader_task.done():
        log_reader_task = asyncio.create_task(read_process_output(bot_process))

    return {"status": "bot started", "pid": bot_process.pid}


@app.post("/stop")
def stop_bot():
    global bot_process

    if bot_process is None:
        return {"status": "not running"}

    try:
        if sys.platform == "win32":
            bot_process.terminate()
        else:
            os.kill(bot_process.pid, signal.SIGTERM)

        bot_process = None
        add_log("⏹️ Bot dihentikan.", "warning")
        return {"status": "bot stopped"}

    except Exception as e:
        return {"error": str(e)}


@app.post("/kill")
def kill_bot():
    """Force kill — bonus endpoint"""
    global bot_process

    if bot_process is None or bot_process.poll() is not None:
        return {"status": "not running"}

    try:
        bot_process.kill()
        bot_process = None
        add_log("💀 Bot di-force kill.", "error")
        return {"status": "bot killed"}
    except Exception as e:
        return {"error": str(e)}


@app.get("/status")
def status():
    global bot_process

    running = bot_process is not None and bot_process.poll() is None
    scraped = get_scraped_count()
    total   = get_total_input()

    return {
        "running":     running,
        "pid":         bot_process.pid if running else None,
        "runtime":     int(time.time() - bot_start_time) if bot_start_time and running else None,
        "scraped":     scraped,
        "total_input": total,
        "progress":    round(scraped / total * 100, 1) if total > 0 else 0,
        "config":      bot_config,
        "log_count":   len(bot_logs),
    }


@app.get("/logs")
def get_logs(limit: int = 100, level: str = "all"):
    filtered = bot_logs if level == "all" else [l for l in bot_logs if l["type"] == level]
    return {"logs": list(reversed(filtered))[:limit], "total": len(filtered)}


@app.get("/logs/stream")
async def stream_logs():
    """SSE — frontend subscribe untuk real-time log"""
    async def generator():
        last_idx = len(bot_logs)
        while True:
            new = bot_logs[last_idx:]
            for entry in new:
                yield f"data: {json.dumps(entry)}\n\n"
            last_idx = len(bot_logs)
            await asyncio.sleep(0.5)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.delete("/logs")
def clear_logs():
    bot_logs.clear()
    return {"status": "logs cleared"}


@app.get("/files")
def list_files():
    """List CSV & TXT files available di folder bot"""
    bot_dir = Path(__file__).parent
    return {
        "csv": [f.name for f in bot_dir.glob("*.csv")],
        "txt": [f.name for f in bot_dir.glob("*.txt")],
    }




@app.post("/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    """Upload CSV ke folder bot, lalu otomatis muncul di dropdown"""
    bot_dir = Path(__file__).parent
    if not file.filename.endswith(".csv"):
        return {"error": "Hanya file .csv yang diperbolehkan"}
    dest = bot_dir / file.filename
    content_bytes = await file.read()
    dest.write_bytes(content_bytes)
    add_log(f"📂 File diupload: {file.filename}", "success")
    return {"filename": file.filename, "size": len(content_bytes)}

@app.get("/hospitals")
def get_hospitals():
    """
    Baca hospitals.csv (daftar target input) dan cross-check
    dengan output.csv untuk tahu status masing-masing RS.
    """
    bot_dir = Path(__file__).parent
    input_file  = bot_dir / bot_config.get("input", "hospitals.csv")
    output_file = bot_dir / bot_config.get("output", "output.csv")

    # Baca input
    if not input_file.exists():
        # cari file CSV pertama yang ada
        csvs = list(bot_dir.glob("*.csv"))
        input_file = csvs[0] if csvs else None

    if not input_file or not input_file.exists():
        return {"hospitals": [], "total": 0}

    with open(input_file, encoding="utf-8-sig") as f:
        reader = csv_module.DictReader(f)
        # support kolom nama_rs atau kolom pertama apapun
        col = "nama_rs" if "nama_rs" in (reader.fieldnames or []) else (reader.fieldnames or ["nama_rs"])[0]
        input_list = [row[col].strip() for row in reader if row.get(col, "").strip()]

    # Baca output untuk cross-check
    scraped_map: dict = {}  # nama_rs.lower() -> row
    if output_file.exists():
        with open(output_file, encoding="utf-8-sig") as f:
            for row in csv_module.DictReader(f):
                key = row.get("nama_rs", "").lower().strip()
                if key:
                    scraped_map[key] = row

    hospitals = []
    for name in input_list:
        key = name.lower()
        if key in scraped_map:
            row = scraped_map[key]
            status = row.get("status", "OK")
        else:
            # Tentukan status berdasarkan apakah bot sedang jalan
            running = bot_process is not None and bot_process.poll() is None
            status = "scraping" if running else "pending"

        hospitals.append({"nama_rs": name, "status": status})

    # Pisahkan yg sedang di-scrape (posisi terakhir di output)
    # Tandai satu entry sebagai "scraping" jika bot running
    running = bot_process is not None and bot_process.poll() is None
    if running:
        scraped_count = len(scraped_map)
        for i, h in enumerate(hospitals):
            if i == scraped_count and h["status"] == "pending":
                hospitals[i]["status"] = "scraping"
                break

    return {"hospitals": hospitals, "total": len(hospitals)}


@app.get("/output")
def get_output(limit: int = 200, offset: int = 0, search: str = ""):
    """
    Baca output.csv — hasil scraping dengan semua field HospitalData.
    Fields: nama_rs, alamat, telepon, rating, jumlah_ulasan,
            jam_operasional, jumlah_kasur, provinsi, website,
            latitude, longitude, status
    """
    bot_dir = Path(__file__).parent
    output_file = bot_dir / bot_config.get("output", "output.csv")

    if not output_file.exists():
        return {"data": [], "total": 0, "fields": []}

    rows = []
    fieldnames = []
    with open(output_file, encoding="utf-8-sig") as f:
        reader = csv_module.DictReader(f)
        fieldnames = reader.fieldnames or []
        for row in reader:
            rows.append(dict(row))

    # Filter search
    if search:
        s = search.lower()
        rows = [
            r for r in rows
            if s in r.get("nama_rs", "").lower()
            or s in r.get("alamat", "").lower()
            or s in r.get("provinsi", "").lower()
        ]

    total = len(rows)
    paginated = rows[offset: offset + limit]

    return {"data": paginated, "total": total, "fields": fieldnames}