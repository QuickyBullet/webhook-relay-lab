"""Run a real HTTP delivery against a disposable loopback receiver."""
import json
import secrets
import tempfile
import threading
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from relay import Relay, signature


@contextmanager
def receiver():
    records = {}
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            key = self.headers["Idempotency-Key"]
            content = self.rfile.read(int(self.headers["Content-Length"]))
            # Simulate a committed write followed by a gateway failure.
            records.setdefault(key, json.loads(content))
            requests.append(key)
            self.send_response(503 if len(requests) == 1 else 200)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()

    def send(key, body):
        client = HTTPConnection(*server.server_address, timeout=3)
        try:
            client.request("POST", "/sales", body, {"Idempotency-Key": key, "Content-Type": "application/json"})
            response = client.getresponse()
            response.read()
            return response.status
        finally:
            client.close()

    try:
        yield send, records, requests
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def run():
    secret = secrets.token_bytes(32)
    now = 1700000000
    sale = {"sale": "S-1042", "currency": "USD", "amount": 12500}
    with tempfile.TemporaryDirectory() as folder, receiver() as (send, records, requests):
        path = Path(folder) / "relay.db"
        relay = Relay(path, lambda: now)
        trace = []
        for event in ("evt-01", "evt-01", "evt-02"):
            body = json.dumps(dict(sale, event=event)).encode()
            result = relay.receive(secret, now, body, signature(secret, now, body))
            trace.append(f"{event}  {result}")
        trace.append(f"HTTP 503  {relay.deliver(send)}")
        relay = Relay(path, lambda: now)
        trace.append(f"restart   {relay.deliver(send)}")
        now += 2
        trace.append(f"HTTP 200  {relay.deliver(send)}")
        if records != {sale["sale"]: sale} or requests != ["S-1042", "S-1042"]:
            raise RuntimeError("Unexpected receiver state")
        if relay.snapshot() != [dict(sale="S-1042", state="sent", attempts=2, last_status=200)]:
            raise RuntimeError("Unexpected outbox state")
        trace.append(f"{len(requests)} HTTP attempts / {len(records)} destination row")
        return trace


if __name__ == "__main__":
    print("\n".join(run()))
