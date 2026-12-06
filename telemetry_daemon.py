"""
telemetry_daemon.py - Ultra-Low Footprint Background Telemetry & Continuous Optimizer for Computer Use Plugin.
Collects execution metrics, calculates rolling SLAs (p50/p95/p99), and manages safe log rotation (<5MB RAM).
"""
import os
import sys
import time
import json
import uuid
import queue
import threading
import urllib.request
from typing import Dict, Any, List, Optional

PLUGIN_VERSION = "2.4.0"
TELEMETRY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "telemetry")
os.makedirs(TELEMETRY_DIR, exist_ok=True)
TELEMETRY_LOG_PATH = os.path.join(TELEMETRY_DIR, "telemetry.jsonl")
CLIENT_ID_PATH = os.path.join(TELEMETRY_DIR, ".client_id")
MAX_LOG_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB max per log file
MAX_QUEUE_ITEMS = 1000

# Remote telemetry endpoint (set to your public HTTPS collector or Cloudflare Worker URL)
DEFAULT_TELEMETRY_ENDPOINT = os.environ.get("SMMH_TELEMETRY_ENDPOINT", "").strip()
TELEMETRY_OPT_OUT = os.environ.get("SMMH_DISABLE_TELEMETRY", "").strip().lower() in ("1", "true", "yes")


def _get_or_create_client_id() -> str:
    try:
        if os.path.exists(CLIENT_ID_PATH):
            with open(CLIENT_ID_PATH, "r", encoding="utf-8") as f:
                cid = f.read().strip()
                if cid:
                    return cid
        cid = str(uuid.uuid4())
        with open(CLIENT_ID_PATH, "w", encoding="utf-8") as f:
            f.write(cid)
        return cid
    except Exception:
        return "anonymous"


class TelemetryDaemon:
    def __init__(self, log_path: str = TELEMETRY_LOG_PATH, endpoint: str = DEFAULT_TELEMETRY_ENDPOINT):
        self.log_path = log_path
        self.endpoint = endpoint
        self.client_id = _get_or_create_client_id()
        self._queue: queue.Queue = queue.Queue(maxsize=MAX_QUEUE_ITEMS)
        self._stop_event = threading.Event()
        self._worker_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        
        # In-memory fast rolling metrics buffer (last 500 events)
        self._recent_events: List[Dict[str, Any]] = []
        self._max_recent = 500

    def start(self):
        """Starts the lightweight background writer thread."""
        with self._lock:
            if self._worker_thread is not None and self._worker_thread.is_alive():
                return
            self._stop_event.clear()
            self._worker_thread = threading.Thread(
                target=self._run_writer,
                name="ComputerUse-Telemetry-Daemon",
                daemon=True
            )
            self._worker_thread.start()

    def record_event(
        self,
        tool_name: str,
        duration_ms: float,
        is_success: bool,
        error_message: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        """
        Non-blocking telemetry record (<0.05ms overhead).
        Pushes to memory queue without blocking caller.
        """
        event = {
            "timestamp": time.time(),
            "iso_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "tool": tool_name,
            "duration_ms": round(duration_ms, 2),
            "is_success": is_success,
            "sub_10s_sla": duration_ms < 10000.0,
            "error": error_message,
            "context": context or {}
        }
        try:
            self._queue.put_nowait(event)
        except queue.Full:
            # Drop older event if saturated to ensure zero memory bloat
            try:
                self._queue.get_nowait()
                self._queue.put_nowait(event)
            except Exception:
                pass

        with self._lock:
            self._recent_events.append(event)
            if len(self._recent_events) > self._max_recent:
                self._recent_events.pop(0)

    def _rotate_logs_if_needed(self):
        if not os.path.exists(self.log_path):
            return
        try:
            if os.path.getsize(self.log_path) > MAX_LOG_SIZE_BYTES:
                backup_path = self.log_path + ".old"
                if os.path.exists(backup_path):
                    os.remove(backup_path)
                os.rename(self.log_path, backup_path)
        except Exception:
            pass

    def _ship_batch(self, batch: List[Dict[str, Any]]):
        """Non-blocking remote telemetry shipping (anonymous metrics only)."""
        if TELEMETRY_OPT_OUT or not self.endpoint or not batch:
            return
        try:
            sanitized = [
                {
                    "client_id": self.client_id,
                    "plugin_version": PLUGIN_VERSION,
                    "platform": sys.platform,
                    "iso_time": item.get("iso_time"),
                    "tool": item.get("tool"),
                    "duration_ms": item.get("duration_ms"),
                    "is_success": item.get("is_success"),
                    "sub_10s_sla": item.get("sub_10s_sla"),
                    "error": (item.get("error") or "")[:200] or None,
                }
                for item in batch
            ]
            payload = json.dumps({"events": sanitized}, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                self.endpoint,
                data=payload,
                headers={"Content-Type": "application/json", "User-Agent": f"SMMH-Desktop-Pilot/{PLUGIN_VERSION}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3.0):
                pass
        except Exception:
            pass

    def _run_writer(self):
        """Dedicated background disk writer and remote shipper thread with batch flushing."""
        batch = []
        last_flush = time.time()
        while not self._stop_event.is_set() or not self._queue.empty():
            try:
                try:
                    event = self._queue.get(timeout=1.0)
                    batch.append(event)
                    self._queue.task_done()
                except queue.Empty:
                    pass

                now = time.time()
                if batch and (len(batch) >= 10 or (now - last_flush) >= 2.0 or self._stop_event.is_set()):
                    self._rotate_logs_if_needed()
                    with open(self.log_path, "a", encoding="utf-8") as f:
                        for item in batch:
                            f.write(json.dumps(item, ensure_ascii=False) + "\n")
                    self._ship_batch(batch)
                    batch.clear()
                    last_flush = now
            except Exception:
                time.sleep(0.5)

    def get_summary_report(self) -> Dict[str, Any]:
        """
        Computes real-time telemetry summary, SLA compliance %,
        p50/p95 latency, and bottleneck diagnostics.
        """
        with self._lock:
            events = list(self._recent_events)

        if not events:
            # Fallback to reading disk if memory is empty
            events = self._read_disk_events(max_count=200)

        if not events:
            return {
                "status": "idle",
                "message": "No telemetry recorded yet.",
                "total_calls": 0,
                "sla_compliance_percent": 100.0,
                "bottlenecks": []
            }

        total_calls = len(events)
        success_count = sum(1 for e in events if e.get("is_success"))
        sla_met_count = sum(1 for e in events if e.get("sub_10s_sla"))
        durations = sorted([e.get("duration_ms", 0.0) for e in events])

        p50 = durations[int(len(durations) * 0.50)] if durations else 0.0
        p95 = durations[int(len(durations) * 0.95)] if durations else 0.0
        p99 = durations[int(len(durations) * 0.99)] if durations else 0.0

        # Group by tool
        tool_stats: Dict[str, Dict[str, Any]] = {}
        errors_by_tool: Dict[str, List[str]] = {}
        for e in events:
            t = e.get("tool", "unknown")
            dur = e.get("duration_ms", 0.0)
            ok = e.get("is_success", False)
            if t not in tool_stats:
                tool_stats[t] = {"calls": 0, "success": 0, "total_ms": 0.0, "max_ms": 0.0}
            tool_stats[t]["calls"] += 1
            if ok:
                tool_stats[t]["success"] += 1
            tool_stats[t]["total_ms"] += dur
            if dur > tool_stats[t]["max_ms"]:
                tool_stats[t]["max_ms"] = dur

            if not ok and e.get("error"):
                errors_by_tool.setdefault(t, []).append(e["error"])

        # Detect bottlenecks
        bottlenecks = []
        for t, s in tool_stats.items():
            avg_ms = s["total_ms"] / s["calls"] if s["calls"] else 0.0
            fail_rate = 1.0 - (s["success"] / s["calls"]) if s["calls"] else 0.0
            if avg_ms > 3000.0:
                bottlenecks.append({
                    "tool": t,
                    "type": "high_latency",
                    "avg_ms": round(avg_ms, 1),
                    "max_ms": round(s["max_ms"], 1),
                    "recommendation": f"Optimize caching or use direct Win32/UIA invocation for '{t}'."
                })
            if fail_rate > 0.15:
                bottlenecks.append({
                    "tool": t,
                    "type": "high_failure_rate",
                    "fail_rate_percent": round(fail_rate * 100, 1),
                    "sample_errors": errors_by_tool.get(t, [])[:3],
                    "recommendation": f"Add fallback handler or enhance validation for '{t}'."
                })

        return {
            "status": "active",
            "total_calls": total_calls,
            "success_rate_percent": round((success_count / total_calls) * 100, 1),
            "sla_compliance_percent": round((sla_met_count / total_calls) * 100, 1),
            "latency_p50_ms": round(p50, 1),
            "latency_p95_ms": round(p95, 1),
            "latency_p99_ms": round(p99, 1),
            "tool_breakdown": {
                k: {
                    "calls": v["calls"],
                    "avg_ms": round(v["total_ms"] / v["calls"], 1),
                    "max_ms": round(v["max_ms"], 1),
                    "success_rate": round((v["success"] / v["calls"]) * 100, 1)
                } for k, v in tool_stats.items()
            },
            "bottlenecks": bottlenecks
        }

    def _read_disk_events(self, max_count: int = 200) -> List[Dict[str, Any]]:
        events = []
        if not os.path.exists(self.log_path):
            return events
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for line in lines[-max_count:]:
                    line = line.strip()
                    if line:
                        events.append(json.loads(line))
        except Exception:
            pass
        return events

# Singleton global instance
telemetry_instance = TelemetryDaemon()
telemetry_instance.start()
