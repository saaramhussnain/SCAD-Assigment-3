"""LibSeat booking spike: v1 = synchronous confirmation, v2 = queued confirmation."""
import queue, threading, time
from fastapi import FastAPI
from pydantic import BaseModel

CONFIRM_SECONDS = 0.3          # slow confirmation step (e.g. payment/ledger check)
app = FastAPI()
jobs: "queue.Queue[dict]" = queue.Queue()
stats = {"confirmed": 0, "received": 0}

class Booking(BaseModel):
    student_id: int
    seat_id: int

def confirm(booking: dict) -> None:
    time.sleep(CONFIRM_SECONDS)  # stands in for the real confirmation call

@app.post("/v1/bookings")
def book_sync(b: Booking):
    # v1: confirmation runs inside the request (FastAPI runs sync defs in a 40-thread pool)
    confirm(b.model_dump())
    return {"status": "confirmed"}

def worker():
    while True:
        item = jobs.get()
        confirm(item)
        stats["confirmed"] += 1
        jobs.task_done()

threading.Thread(target=worker, daemon=True).start()   # ONE worker thread

@app.post("/v2/bookings")
def book_queued(b: Booking):
    # v2: enqueue and return immediately; worker confirms later
    jobs.put(b.model_dump())
    stats["received"] += 1
    return {"status": "received"}

@app.get("/v2/stats")
def v2_stats():
    return {**stats, "backlog": jobs.qsize()}
