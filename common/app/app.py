"""SafeDrive claims portal - a tiny web app used as the workload in every notebook.

Endpoints
  /            page with the instance ID and Availability Zone that served the request
  /health      200 "ok" (load balancer and Route 53 health checks)
  /work?ms=N   burns CPU for N milliseconds (drives CPU for scaling and alarm exercises)
  /error       returns HTTP 500 (drives 5XX metrics and alarms)
  /slow?ms=N   sleeps N milliseconds (drives latency metrics)
Every request is written to /var/log/cloudops-app/access.log as one JSON line.
"""
import json
import os
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

LOG = "/var/log/cloudops-app/access.log"
IMDS = "http://169.254.169.254/latest"


def imds(path):
    try:
        req = urllib.request.Request(f"{IMDS}/api/token", method="PUT",
                                     headers={"X-aws-ec2-metadata-token-ttl-seconds": "300"})
        token = urllib.request.urlopen(req, timeout=1).read().decode()
        req = urllib.request.Request(f"{IMDS}/meta-data/{path}", headers={"X-aws-ec2-metadata-token": token})
        return urllib.request.urlopen(req, timeout=1).read().decode()
    except Exception:  # noqa: BLE001
        return "unknown"


INSTANCE, AZ = imds("instance-id"), imds("placement/availability-zone")
VERSION = os.environ.get("APP_VERSION", "v1")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        start = time.time()
        url = urlparse(self.path)
        ms = int(parse_qs(url.query).get("ms", ["200"])[0])
        status, body = 200, f"SafeDrive claims portal {VERSION} | instance {INSTANCE} | {AZ}\n"
        if url.path == "/health":
            body = "ok\n"
        elif url.path == "/work":
            end = time.time() + ms / 1000
            while time.time() < end:
                sum(i * i for i in range(1000))
            body = f"worked {ms} ms on {INSTANCE}\n"
        elif url.path == "/slow":
            time.sleep(ms / 1000)
            body = f"slept {ms} ms on {INSTANCE}\n"
        elif url.path == "/error":
            status, body = 500, "simulated error\n"
        elif url.path != "/":
            status, body = 404, "not found\n"
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Cache-Control", "max-age=30" if url.path == "/" else "no-store")
        self.end_headers()
        self.wfile.write(body.encode())
        with open(LOG, "a") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "path": url.path,
                                "status": status, "ms": round((time.time() - start) * 1000, 1),
                                "instance": INSTANCE, "client": self.client_address[0]}) + "\n")

    def log_message(self, *args):  # silence the default stderr log
        pass


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    ThreadingHTTPServer(("0.0.0.0", 80), Handler).serve_forever()
