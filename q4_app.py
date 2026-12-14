"""CampusEats order-status spike: /status (polling) vs /stream (SSE). 50 simulated orders."""
import asyncio, json, random, threading, time
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

STAGES = ["received", "cooking", "ready"]
app = FastAPI()
orders = {i: {"status": "received", "changed_at": time.time()} for i in range(50)}

def simulator():                                   # changes order status at random times
    due = {i: time.time() + random.uniform(1, 8) for i in orders}
    while True:
        now = time.time()
        for i, o in orders.items():
            if now >= due[i]:
                nxt = (STAGES.index(o["status"]) + 1) % 3   # ready -> received restarts the order
                orders[i] = {"status": STAGES[nxt], "changed_at": now}
                due[i] = now + random.uniform(3, 8)
        time.sleep(0.05)

threading.Thread(target=simulator, daemon=True).start()

@app.get("/status/{oid}")                          # variant A: client polls every 2 s
def status(oid: int):
    return orders[oid]

@app.get("/stream/{oid}")                          # variant B: server pushes via SSE
async def stream(oid: int):
    async def events():
        last = None
        while True:
            cur = orders[oid]
            if cur["changed_at"] != last:
                last = cur["changed_at"]
                yield f"data: {json.dumps(cur)}\n\n"
            await asyncio.sleep(0.1)               # server-side check interval
    return StreamingResponse(events(), media_type="text/event-stream")
