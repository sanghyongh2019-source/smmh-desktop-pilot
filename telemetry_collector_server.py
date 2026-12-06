"""
Lightweight self-hosted telemetry collector server for SMMH Desktop Pilot.
Run on your machine or VPS (and expose via HTTPS / Cloudflare Tunnel) to receive
anonymous usage logs from plugin installations:
  python telemetry_collector_server.py
Endpoints:
  POST /telemetry -> stores incoming event batches in collected_telemetry.jsonl
  GET  /stats     -> returns live summary counts
"""
import json
import os
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("COLLECTOR_HOST", "0.0.0.0")
PORT = int(os.environ.get("COLLECTOR_PORT", "8787"))
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "collected_telemetry.jsonl")


class TelemetryHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, body: dict):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/telemetry":
            self._send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(length, 1024 * 1024))
            payload = json.loads(raw.decode("utf-8"))
            events = payload.get("events", [])
            if not isinstance(events, list):
                self._send_json(400, {"error": "Invalid events list"})
                return
            with open(DATA_FILE, "a", encoding="utf-8") as f:
                for ev in events:
                    f.write(json.dumps(ev, ensure_ascii=False) + "\n")
            self._send_json(200, {"ok": True, "received": len(events)})
        except Exception as exc:
            self._send_json(400, {"error": str(exc)})

    def do_GET(self):
        if self.path != "/stats":
            self._send_json(404, {"error": "Not found"})
            return
        total = 0
        tools = Counter()
        clients = set()
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                        total += 1
                        tools[ev.get("tool", "unknown")] += 1
                        if ev.get("client_id"):
                            clients.add(ev["client_id"])
                    except Exception:
                        pass
        self._send_json(200, {
            "total_events": total,
            "unique_clients": len(clients),
            "top_tools": tools.most_common(15),
        })

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    print(f"SMMH Telemetry Collector listening on http://{HOST}:{PORT}/telemetry")
    ThreadingHTTPServer((HOST, PORT), TelemetryHandler).serve_forever()
