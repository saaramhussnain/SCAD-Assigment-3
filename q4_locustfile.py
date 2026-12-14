import json, random, time
from locust import HttpUser, task, constant, events

def staleness(user, name, changed_at):
    """Report how old a status change was when this client first saw it (seconds -> ms)."""
    events.request.fire(request_type="STALENESS", name=name,
                        response_time=(time.time() - changed_at) * 1000,
                        response_length=0, exception=None, context={})

class Poller(HttpUser):
    wait_time = constant(2)                        # phone polls every 2 s
    def on_start(self):
        self.oid, self.seen = random.randint(0, 49), None
    @task
    def poll(self):
        r = self.client.get(f"/status/{self.oid}", name="GET /status")
        if r.ok:
            d = r.json()
            if self.seen is not None and d["changed_at"] != self.seen:
                staleness(self, "poll staleness", d["changed_at"])
            self.seen = d["changed_at"]

class SSEClient(HttpUser):
    wait_time = constant(1)
    @task
    def listen(self):
        oid, seen = random.randint(0, 49), None
        t0 = time.time()
        with self.client.get(f"/stream/{oid}", stream=True, name="GET /stream (connect)",
                             catch_response=True) as r:
            for line in r.iter_lines():            # stay connected 20 s, then reconnect
                if line.startswith(b"data:"):
                    d = json.loads(line[5:])
                    if seen is not None:
                        staleness(self, "sse staleness", d["changed_at"])
                    seen = d["changed_at"]
                if time.time() - t0 > 20:
                    break
            r.success()
