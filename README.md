# SCAD Assignment 3 – Q3 (LibSeat) and Q4 (CampusEats)


AI tool used: Claude Sonnet 5.5 (claude.ai). The prompts are in the assignment report.

```
.
├── README.md
├── q3_libseat/          app.py, locustfile.py, run.sh, results/
├── q4_campuseats/       app.py, locustfile.py, run.sh, results/
└── screenshots/         PNG screenshots of the Locust reports
```

## Requirements
Python 3.10+ and:
```
pip install fastapi uvicorn locust requests
```

---

## Q3 – LibSeat: synchronous (v1) vs queued (v2) booking

When bookings open at 8:00 am each booking needs a ~300 ms confirmation step.
Target: **p95 ≤ 1 s** at peak (600 students).

| Endpoint | Behaviour | Response |
|---|---|---|
| `POST /v1/bookings` | Runs the 300 ms confirmation inside the request | `{"status": "confirmed"}` |
| `POST /v2/bookings` | Puts the booking on a queue; one worker thread confirms it later | `{"status": "received"}` |
| `GET /v2/stats` | Shows `received`, `confirmed` and queue `backlog` | JSON |

### How to run
Quick way (starts the server, runs a 60 s test, saves results):
```
cd q3_libseat
chmod +x run.sh
./run.sh V1 100        # V1 or V2; users 100 / 200 / 600
```
Manual way (two terminals):
```
cd q3_libseat
uvicorn app:app --port 8001                      # terminal 1
locust -f locustfile.py V1 --headless -u 100 -r 20 -t 60s --host http://127.0.0.1:8001   # terminal 2
curl http://127.0.0.1:8001/v2/stats              # v2 backlog afterwards
```
Results go to `q3_libseat/results/` (CSV + HTML; V2 backlog in `V2_<users>_stats.json`).
Interactive mode: drop `--headless` and open http://localhost:8089.

### Test design (one variable per run)
Fixed: `wait_time = between(1, 2)` s, spawn rate 20 users/s, duration 60 s, fresh single-worker server per run.
Changed: only the endpoint (V1/V2) or only the users (100, 200, and an extra 600 = the whole student group).

### Results (p95, 60 s runs, 0 failures)
| Users | v1 p95 | v1 req/s | v2 p95 | v2 req/s | v2 backlog at end |
|---|---|---|---|---|---|
| 100 | 301 ms | 54.1 | 4 ms | 65.5 | 3,727 |
| 200 | 330 ms | 103.5 | 4 ms | 124.9 | 7,296 |
| 600 | **3,100 ms** | 121.5 | 12 ms | 307.3 | 18,247 |

### Findings
- At 100 and 200 users both variants meet p95 ≤ 1 s.
- At 600 users v1 **fails** (3.1 s): FastAPI runs a normal `def` endpoint in a 40-thread pool, so the ceiling is 40 / 0.3 s ≈ 133 requests/s.
- v2 meets the number, but it measures "received", not "confirmed".
- New trade-offs of v2: delayed confirmation (one worker = 3.3 bookings/s, so 600 bookings take ≈ 180 s); lost work if the in-memory queue crashes; seat conflicts found late; duplicate submissions need an idempotency key; fairness and queue monitoring.
- Fixes to try: persist jobs in the database, use several workers, or keep v1 with a larger thread pool, then re-test.

---

## Q4 – CampusEats: polling vs server-sent events (SSE)

Students want to see order status (**received → cooking → ready**) change within **3 seconds**.

| Endpoint | Variant | How it works |
|---|---|---|
| `GET /status/{id}` | Polling | The phone calls it every 2 s |
| `GET /stream/{id}` | SSE | One open connection; the server pushes each change |

A simulator thread moves **50 orders** through the statuses at random times (a change every 3–8 s per order). `q4_campuseats/app.py` is **37 lines** (limit 60).

### How to run
Quick way:
```
cd q4_campuseats
chmod +x run.sh
./run.sh Poller 50     # Poller or SSEClient; users 50 / 100 / 200
```
Manual way (two terminals):
```
cd q4_campuseats
uvicorn app:app --port 8002                      # terminal 1
locust -f locustfile.py Poller    --headless -u 100 -r 10 -t 60s --host http://127.0.0.1:8002   # terminal 2
locust -f locustfile.py SSEClient --headless -u 100 -r 10 -t 60s --host http://127.0.0.1:8002
```
Results go to `q4_campuseats/results/`.

### What is measured
- Requests handled / connections and response time (normal Locust rows).
- **Staleness** = time the client first sees a status change − time the server made it. It appears as extra Locust rows `poll staleness` and `sse staleness` (value in ms). A client's first reading is skipped, so only real updates count.

### Test design (one variable per run)
Fixed: 60 s duration, spawn rate 10 users/s. Polling users: `constant(2)` s. SSE users: stay connected 20 s then reconnect; the server checks for changes every 0.1 s.
Changed: the variant and the users (50, 100, 200).

### Results (0 failures)
| Variant | Users | Requests / connections | Changes observed | p95 response | p95 staleness | Max staleness | Meets 3 s? |
|---|---|---|---|---|---|---|---|
| Polling | 50 | 1,460 | 505 | 11 ms | 1,900 ms | 2,008 ms | Yes |
| SSE | 50 | 100 connections | 562 | 47 ms | 96 ms | 101 ms | Yes |
| Polling | 100 | 2,800 | 980 | 13 ms | 1,900 ms | 2,015 ms | Yes |
| SSE | 100 | 198 connections | 1,046 | 20 ms | 96 ms | 102 ms | Yes |
| Polling | 200 | 5,100 | 1,819 | 19 ms | 1,900 ms | 2,025 ms | Yes |
| SSE | 200 | 338 connections | 1,931 | 16 ms | 97 ms | 105 ms | Yes |

### Findings
- Polling meets the 3 s scenario with about 1 s of margin; staleness is set by the 2 s interval, not by server load. A 3 s interval would fail.
- SSE meets it easily (p95 ≈ 0.1 s, set by the 0.1 s server check).
- Cost: polling makes many requests returning unchanged data (≈ 85 requests/s at 200 users); SSE keeps one open connection per phone, which needs an async server and care with connection limits, proxy timeouts and reconnects.

---

## Limitations
- The Locust screenshots in `screenshots/` come from the HTML reports of these runs.
- Server and Locust ran on the same single CPU core, so absolute numbers are indicative. Re-run on your own machine and compare the ranking and the saturation points.
- Q3: neither variant checks seat availability (timing only); a real system needs a `UNIQUE(seat_id, time_slot)` constraint. Locust users re-book every 1–2 s, so the v2 backlog exaggerates real load.
- Q4: 200 users is below the ~800 orders expected at lunch, so the 800-user result is an extrapolation; server and clients share one clock, so real phones would need a different staleness measurement.
