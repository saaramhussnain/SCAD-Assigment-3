# SCAD Assignment 3 – code for Q3 (LibSeat) and Q4 (CampusEats)

AI tool: Claude Sonnet 5.5 (claude.ai). Python 3.10+, `pip install fastapi uvicorn locust requests`.

## Q3 – LibSeat booking: sync (v1) vs queued (v2)
```
cd q3_libseat
uvicorn app:app --port 8001            # terminal 1
locust -f locustfile.py V1 --headless -u 100 -r 20 -t 60s --host http://127.0.0.1:8001   # terminal 2 (V1 or V2, -u 100/200/600)
./run.sh V1 100                        # or: starts server, runs 60 s test, saves results/ (csv + html)
curl http://127.0.0.1:8001/v2/stats    # shows queue backlog for v2
```
One variable changes per run: either the endpoint (V1/V2) or the user count (100/200/600). Spawn rate (20/s), duration (60 s), wait_time (1-2 s) are fixed.

## Q4 – CampusEats order status: polling vs SSE
```
cd q4_campuseats
./run.sh Poller 50      # also 100, 200;  SSEClient 50/100/200
```
`app.py` is 37 lines. Staleness = (time client first saw a status change) - (server time of change), reported by the locustfile as a "STALENESS" row.

## Notes
Server and Locust ran on the same single-core machine, so absolute numbers are indicative; re-run on your own PC/VM and replace the results.
