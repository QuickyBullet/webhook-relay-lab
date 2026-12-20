"""Read one contact property, reconcile IDs, and test a failed page on loopback."""
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, ProxyHandler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-to-sale"))
from reconcile import DEMO, audit

PATH = "/crm/v3/objects/contacts"
FIELD = "external_lead_id"
API = "https://api.hubapi.com"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Redirect refused")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", value):
        raise ValueError("Missing or invalid identifier")
    return value


def fetch(origin, token=None, pause=time.sleep):
    if origin == API:
        if not token:
            raise ValueError("A read-only token is required")
    elif token is not None or not re.fullmatch(r"http://127\.0\.0\.1:[0-9]+", origin):
        raise ValueError("Unsupported connection")
    client = build_opener(ProxyHandler({}), NoRedirect())
    params = {"limit": 100, "properties": FIELD}
    seen, contacts, trace = set(), {}, []
    for _ in range(500):
        req = Request(origin + PATH + "?" + urlencode(params))
        if token:
            req.add_header("Authorization", "Bearer " + token)
        for attempt in range(3):
            try:
                with client.open(req, timeout=8) as res:
                    if res.status != 200:
                        raise ValueError("Incomplete page")
                    page = json.load(res)
                    trace.append(res.status)
                break
            except HTTPError as exc:
                exc.close()
                trace.append(exc.code)
                if attempt == 2 or exc.code not in (429, 502, 503, 504):
                    raise
                wait = exc.headers.get("Retry-After", str(2 ** attempt))
                if not wait.isdigit() or int(wait) > 30:
                    raise
                pause(int(wait))
        if not isinstance(page, dict) or not isinstance(page.get("results"), list):
            raise ValueError("Bad contact page")
        for item in page["results"]:
            key = identifier(item["id"])
            lead = identifier(item["properties"][FIELD])
            if contacts.setdefault(key, lead) != lead:
                raise ValueError("Contact changed between pages")
        if "paging" not in page or page["paging"] == {}:
            if len(set(contacts.values())) != len(contacts):
                raise ValueError("Multiple contacts share a lead ID")
            return sorted(contacts.values()), trace
        cursor = page["paging"]["next"]["after"]
        if not isinstance(cursor, str) or not cursor or cursor in seen:
            raise ValueError("Invalid or repeated cursor")
        seen.add(cursor)
        params["after"] = cursor
    raise ValueError("Page limit reached")


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        cursor = query.get("after", [""])[0]
        if (url.path != PATH or self.headers.get("Authorization") or
                query.get("properties") != [FIELD] or query.get("limit") != ["100"]):
            return self.send_error(400)
        if cursor == "104" and not self.server.failed:
            self.server.failed = True
            return self.send_error(503)
        if cursor not in ("", "104"):
            return self.send_error(400)
        ids = [3, 4, 5, 7] if cursor else [1, 2, 3]
        body = {"results": [{"id": str(100 + n), "properties": {FIELD: f"L{n:02}"}}
                            for n in ids]}
        if not cursor:
            body["paging"] = {"next": {"after": "104"}}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())


def demo():
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        server.failed = False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            leads, trace = fetch(f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            thread.join()
    data = dict(DEMO, crm=[(lead,) for lead in leads])
    result = audit(data)
    return {"http": trace, "forms": [row[0] for row in data["forms"]],
            "crm": leads, "report": result}


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        print(json.dumps(demo(), indent=2))
    elif sys.argv[1:] == ["--hubspot-count"]:
        ids, statuses = fetch(API, os.environ.get("HUBSPOT_TOKEN"))
        print(f"{len(ids)} distinct lead IDs across {statuses.count(200)} pages")
    else:
        sys.exit("Use --demo for synthetic data or --hubspot-count for an authorized test portal.")
