"""
LIFELINE GRAPH — Zero-Dependency Full-Stack HTTP Server & REST API
Runs on Python 3.10+ standard library (ThreadingHTTPServer + sqlite3).

Usage:
    python server.py [port]
Default port: 8080
"""

import csv
import gzip
import hashlib
import hmac
import io
import json
import mimetypes
import os
import re
import secrets
import smtplib
import sys
import threading
import traceback
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

from ai_analyst import answer_chatbot_message, build_ai_analyst_report
from database import (
    get_conn,
    hash_password,
    init_db,
    utc_now,
    verify_password,
)
from enterprise import SCENARIO_TYPES, compute_dependency_intelligence, run_disruption_simulation
from blast_radius import BLAST_SCENARIOS, DEFAULT_VULN_WEIGHTS, compute_separated_vulnerability, run_blast_radius_simulation
from data_quality import compute_data_quality_report
from graph_analytics import compute_graph_analytics
from migrations import run_migrations
from seed_expansion import seed_expansion
from engine import (
    MATCH_WEIGHTS,
    compute_supplier_criticality,
    compute_vulnerability_report,
    detect_duplicates,
    find_alternative_suppliers,
    haversine_km,
    hydrate_company,
    hydrate_supplier,
)

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
PORT = int(os.environ.get("PORT") or (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8080))
HOST = os.environ.get("HOST", "0.0.0.0")
ALLOW_DEMO_LOGIN = os.environ.get("ALLOW_DEMO_LOGIN", "false").lower() in ("1", "true", "yes")
ALLOW_DEV_RESET_PREVIEW = os.environ.get("ALLOW_DEV_RESET_PREVIEW", "false").lower() in ("1", "true", "yes")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGINS", "*")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Simple in-memory rate limiters
import time as _time
_LOGIN_FAILS: Dict[str, Any] = {}
_RESET_REQS: Dict[str, List[float]] = {}
_MAX_LOGIN_FAILS = 5
_LOCKOUT_SECONDS = 60
_MAX_RESET_PER_WINDOW = 3
_RESET_WINDOW_SECONDS = 600


def _hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.strip().upper().encode("utf-8")).hexdigest()


def _check_reset_rate_limit(ip: str, email: str) -> Optional[int]:
    key = f"{ip}:{email}"
    now = _time.time()
    hits = [t for t in _RESET_REQS.get(key, []) if now - t < _RESET_WINDOW_SECONDS]
    _RESET_REQS[key] = hits
    if len(hits) >= _MAX_RESET_PER_WINDOW:
        return max(1, int(_RESET_WINDOW_SECONDS - (now - hits[0])))
    hits.append(now)
    return None


def _send_reset_email(to_email: str, full_name: str, reset_code: str) -> bool:
    host = (os.environ.get("SMTP_HOST") or "").strip()
    user = (os.environ.get("SMTP_USER") or "").strip()
    pw = os.environ.get("SMTP_PASS") or ""
    if not host:
        return False
    port = int(os.environ.get("SMTP_PORT") or 587)
    sender = (os.environ.get("SMTP_FROM") or user or "no-reply@lifelinegraph.app").strip()
    msg = EmailMessage()
    msg["Subject"] = "LIFELINE GRAPH — Password Reset Code"
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(
        f"Hello {full_name},\n\n"
        f"Your one-time password reset code is: {reset_code}\n\n"
        f"This code expires in 15 minutes and can be used once.\n"
        f"If you did not request a reset, you can safely ignore this email.\n\n"
        f"— LIFELINE GRAPH Security"
    )
    with smtplib.SMTP(host, port, timeout=10) as smtp:
        smtp.starttls()
        if user and pw:
            smtp.login(user, pw)
        smtp.send_message(msg)
    return True


def _check_rate_limit(ip: str, email: str) -> Optional[int]:
    key = f"{ip}:{email}"
    rec = _LOGIN_FAILS.get(key)
    if not rec:
        return None
    count, unlock_ts = rec
    now = _time.time()
    if unlock_ts and now < unlock_ts:
        return max(1, int(unlock_ts - now))
    if unlock_ts and now >= unlock_ts:
        _LOGIN_FAILS.pop(key, None)
    return None


def _record_login_fail(ip: str, email: str):
    key = f"{ip}:{email}"
    count, _ = _LOGIN_FAILS.get(key, (0, 0))
    count += 1
    unlock_ts = _time.time() + _LOCKOUT_SECONDS if count >= _MAX_LOGIN_FAILS else 0
    _LOGIN_FAILS[key] = (count, unlock_ts)


def _clear_login_fails(ip: str, email: str):
    _LOGIN_FAILS.pop(f"{ip}:{email}", None)


def log_audit(conn, user: Optional[Dict[str, Any]], action: str, entity_type: str, entity_id: str, details: str):
    actor_id = user["id"] if user else "ANON"
    actor_name = user["full_name"] if user else "Public Visitor"
    actor_role = user["role"] if user else "public"
    conn.execute(
        "INSERT INTO audit_logs (actor_id, actor_name, actor_role, action, entity_type, entity_id, details, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (actor_id, actor_name, actor_role, action, entity_type, entity_id, details, utc_now()),
    )


def gen_id(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(3).upper()}"


def parse_bool(val: Optional[str]) -> bool:
    return str(val or "").lower() in ("1", "true", "yes")


# Performance, Concurrency & Queue Tuning
MAX_BODY_BYTES = int(os.environ.get("MAX_BODY_BYTES") or (2 * 1024 * 1024))
MAX_CONCURRENT_REQUESTS = int(os.environ.get("MAX_CONCURRENT_REQUESTS") or 64)
REQUEST_QUEUE_SIZE = int(os.environ.get("REQUEST_QUEUE_SIZE") or 128)
SOCKET_TIMEOUT_SECONDS = float(os.environ.get("SOCKET_TIMEOUT_SECONDS") or 15.0)
CACHE_TTL_SECONDS = float(os.environ.get("CACHE_TTL_SECONDS") or 30.0)
SLOW_REQUEST_MS = float(os.environ.get("SLOW_REQUEST_MS") or 300.0)

_STARTED_AT = _time.time()
_CONCURRENCY_SEM = threading.BoundedSemaphore(MAX_CONCURRENT_REQUESTS)
_CACHE_LOCK = threading.RLock()
_CACHE_VERSION = 0
_SNAPSHOT_CACHE: Dict[str, Any] = {"version": -1, "ts": 0.0, "data": None}
_COMPUTE_CACHE: Dict[str, Any] = {}  # key -> (version, ts, value)
_STATIC_CACHE: Dict[str, Any] = {}   # path -> (mtime, raw_bytes, gz_bytes, etag, ctype)

_METRICS_LOCK = threading.Lock()
_METRICS: Dict[str, Any] = {
    "total_requests": 0,
    "inflight": 0,
    "peak_inflight": 0,
    "errors_5xx": 0,
    "rejected_503": 0,
    "slow_requests": 0,
    "cache_hits": 0,
    "cache_misses": 0,
    "total_latency_ms": 0.0,
    "last_cleanup_at": None,
}


def _bump_metric(key: str, inc: float = 1):
    with _METRICS_LOCK:
        _METRICS[key] = _METRICS.get(key, 0) + inc


def _invalidate_cache():
    global _CACHE_VERSION
    with _CACHE_LOCK:
        _CACHE_VERSION += 1
        _SNAPSHOT_CACHE["data"] = None
        _COMPUTE_CACHE.clear()


def _cache_get(key: str):
    now = _time.time()
    with _CACHE_LOCK:
        entry = _COMPUTE_CACHE.get(key)
        if entry and entry[0] == _CACHE_VERSION and (now - entry[1]) < CACHE_TTL_SECONDS:
            _bump_metric("cache_hits")
            return entry[2]
    _bump_metric("cache_misses")
    return None


def _cache_set(key: str, value: Any):
    with _CACHE_LOCK:
        if len(_COMPUTE_CACHE) > 256:
            _COMPUTE_CACHE.clear()
        _COMPUTE_CACHE[key] = (_CACHE_VERSION, _time.time(), value)


def _cleanup_stale_state(conn=None):
    """Prune expired rate-limit entries, sessions, and reset tokens to prevent memory/DB bloat."""
    now = _time.time()
    stale_login = [k for k, (_, unlock) in list(_LOGIN_FAILS.items()) if unlock and now > unlock + 300]
    for k in stale_login:
        _LOGIN_FAILS.pop(k, None)
    stale_reset = [k for k, hits in list(_RESET_REQS.items()) if not hits or (now - hits[-1]) > _RESET_WINDOW_SECONDS]
    for k in stale_reset:
        _RESET_REQS.pop(k, None)
    if conn is not None:
        now_iso = utc_now()
        try:
            conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now_iso,))
            conn.execute("DELETE FROM password_reset_tokens WHERE expires_at < ? OR used = 1", (now_iso,))
            conn.commit()
        except Exception:
            pass
    with _METRICS_LOCK:
        _METRICS["last_cleanup_at"] = utc_now()


class LifelineHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = REQUEST_QUEUE_SIZE


class LifelineHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    timeout = SOCKET_TIMEOUT_SECONDS

    def setup(self):
        super().setup()
        try:
            self.connection.settimeout(SOCKET_TIMEOUT_SECONDS)
        except Exception:
            pass

    def _accepts_gzip(self) -> bool:
        return "gzip" in (self.headers.get("Accept-Encoding") or "").lower()

    def _safe_write(self, body: bytes):
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError):
            pass

    def log_message(self, format, *args):
        # Suppress noisy static-asset stdout churn; keep API logs concise
        if args and isinstance(args[0], str) and args[0].startswith("GET /api/health"):
            return
        sys.stdout.write(f"[LIFELINE] {self.address_string()} - {format % args}\n")

    # ------------------------------------------------------------------
    # Response helpers (with gzip compression + Server-Timing header)
    # ------------------------------------------------------------------
    def _send_json(self, data: Any, status: int = 200, extra_headers: Optional[Dict[str, str]] = None):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        use_gz = len(raw) > 512 and self._accepts_gzip()
        body = gzip.compress(raw, compresslevel=5) if use_gz else raw
        t0 = getattr(self, "_req_t0", None)
        if status >= 500:
            _bump_metric("errors_5xx")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            if use_gz:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Access-Control-Allow-Origin", ALLOWED_ORIGIN)
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
            if t0 is not None:
                dur = (_time.perf_counter() - t0) * 1000.0
                self.send_header("Server-Timing", f"app;dur={dur:.1f}")
            if extra_headers:
                for hk, hv in extra_headers.items():
                    self.send_header(hk, hv)
            self.end_headers()
            self._safe_write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError):
            pass

    def _send_text(self, text: str, content_type: str = "text/plain; charset=utf-8", status: int = 200, filename: Optional[str] = None):
        raw = text.encode("utf-8")
        use_gz = len(raw) > 512 and self._accepts_gzip()
        body = gzip.compress(raw, compresslevel=5) if use_gz else raw
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            if use_gz:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Access-Control-Allow-Origin", ALLOWED_ORIGIN)
            self.end_headers()
            self._safe_write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError):
            pass

    def _read_json(self) -> Dict[str, Any]:
        raw_len = self.headers.get("Content-Length") or "0"
        try:
            length = int(raw_len)
        except ValueError:
            raise ValueError("Invalid Content-Length header")
        if length < 0:
            raise ValueError("Negative Content-Length header")
        if length > MAX_BODY_BYTES:
            raise OverflowError(f"Request body exceeds limit ({MAX_BODY_BYTES // 1024} KB)")
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw.strip() else {}

    def _get_auth_user(self, conn) -> Optional[Dict[str, Any]]:
        auth = self.headers.get("Authorization") or ""
        token = None
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
        if not token:
            return None
        row = conn.execute(
            """SELECT u.id, u.email, u.full_name, u.role, u.entity_id, u.is_demo, s.expires_at
               FROM sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token = ?""",
            (token,),
        ).fetchone()
        if not row:
            return None
        if row["expires_at"] < utc_now():
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None
        return {
            "id": row["id"],
            "email": row["email"],
            "full_name": row["full_name"],
            "role": row["role"],
            "entity_id": row["entity_id"],
            "is_demo": bool(row["is_demo"]),
        }

    def _require_auth(self, conn, roles: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        user = self._get_auth_user(conn)
        if not user:
            self._send_json({"error": "Authentication required. Please sign in."}, 401)
            return None
        if roles and user["role"] not in roles:
            self._send_json({"error": f"Forbidden: requires role {', '.join(roles)}."}, 403)
            return None
        return user

    def _create_session(self, conn, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?,?,?,?)",
            (token, user_id, utc_now(), expires),
        )
        return token

    # ------------------------------------------------------------------
    # Static File Serving (Cached + Pre-Gzipped + ETag 304)
    # ------------------------------------------------------------------
    def _serve_static(self, path: str):
        clean_path = unquote(path).split("?")[0]
        rel = "index.html" if clean_path in ("/", "") else clean_path.lstrip("/")
        target = os.path.normpath(os.path.join(STATIC_DIR, rel))
        if not target.startswith(os.path.normpath(STATIC_DIR)):
            self._send_json({"error": "Forbidden"}, 403)
            return
        if not os.path.isfile(target):
            target = os.path.join(STATIC_DIR, "index.html")
            if not os.path.isfile(target):
                self._send_json({"error": "Static assets not found"}, 404)
                return
        mtime = os.path.getmtime(target)
        cached = _STATIC_CACHE.get(target)
        if not cached or cached[0] != mtime:
            ctype, _ = mimetypes.guess_type(target)
            if target.endswith(".js"):
                ctype = "application/javascript; charset=utf-8"
            elif target.endswith(".css"):
                ctype = "text/css; charset=utf-8"
            elif target.endswith(".html"):
                ctype = "text/html; charset=utf-8"
            elif target.endswith(".svg"):
                ctype = "image/svg+xml"
            else:
                ctype = ctype or "application/octet-stream"
            with open(target, "rb") as f:
                raw = f.read()
            gz = gzip.compress(raw, compresslevel=5) if len(raw) > 512 and (ctype.startswith("text/") or "javascript" in ctype or "svg" in ctype) else None
            etag = '"' + hashlib.sha256(raw).hexdigest()[:16] + '"'
            cached = (mtime, raw, gz, etag, ctype)
            _STATIC_CACHE[target] = cached
        _, raw, gz, etag, ctype = cached
        is_html = target.endswith(".html")
        cache_hdr = "no-cache" if is_html else "public, max-age=300"
        if self.headers.get("If-None-Match") == etag:
            try:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", cache_hdr)
                self.end_headers()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            return
        use_gz = gz is not None and self._accepts_gzip()
        body = gz if use_gz else raw
        try:
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            if use_gz:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache_hdr)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self._safe_write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError):
            pass

    # ------------------------------------------------------------------
    # HTTP Methods Router
    # ------------------------------------------------------------------
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.end_headers()

    def _handle_safe(self, method: str):
        self._req_t0 = _time.perf_counter()
        if not _CONCURRENCY_SEM.acquire(timeout=2.0):
            _bump_metric("rejected_503")
            self._send_json({"error": "Server busy — please retry shortly."}, 503, {"Retry-After": "2"})
            return
        with _METRICS_LOCK:
            _METRICS["inflight"] += 1
            if _METRICS["inflight"] > _METRICS["peak_inflight"]:
                _METRICS["peak_inflight"] = _METRICS["inflight"]
            _METRICS["total_requests"] += 1
            req_num = _METRICS["total_requests"]
        try:
            self._dispatch(method, periodic_cleanup=(req_num % 250 == 0))
        except OverflowError as e:
            self._send_json({"error": str(e)}, 413)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON body"}, 400)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except Exception as e:
            traceback.print_exc()
            self._send_json({"error": str(e)}, 500)
        finally:
            dur = (_time.perf_counter() - self._req_t0) * 1000.0
            with _METRICS_LOCK:
                _METRICS["inflight"] = max(0, _METRICS["inflight"] - 1)
                _METRICS["total_latency_ms"] += dur
                if dur > SLOW_REQUEST_MS:
                    _METRICS["slow_requests"] += 1
            _CONCURRENCY_SEM.release()

    def do_GET(self):
        self._handle_safe("GET")

    def do_POST(self):
        self._handle_safe("POST")

    def do_PUT(self):
        self._handle_safe("PUT")

    def do_PATCH(self):
        self._handle_safe("PATCH")

    def do_DELETE(self):
        self._handle_safe("DELETE")

    def _dispatch(self, method: str, periodic_cleanup: bool = False):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = parse_qs(parsed.query)

        if not path.startswith("/api/"):
            self._serve_static(path)
            return

        conn = get_conn()
        try:
            changes_before = conn.total_changes
            self._route_api(conn, method, path, qs)
            # Automatically invalidate read cache whenever ANY API write mutates DB rows
            if method != "GET" and conn.total_changes > changes_before:
                _invalidate_cache()
            if periodic_cleanup:
                _cleanup_stale_state(conn)
        except (ValueError, TypeError, KeyError) as e:
            conn.rollback()
            self._send_json({"error": f"Invalid input: {e}"}, 400)
        finally:
            conn.close()

    def _q(self, qs: dict, key: str, default: Optional[str] = None) -> Optional[str]:
        vals = qs.get(key)
        return vals[0] if vals else default

    def _load_all(self, conn):
        # Never serve pre-write cached snapshot inside a request that has already mutated DB rows!
        if conn.total_changes == 0:
            now = _time.time()
            with _CACHE_LOCK:
                if _SNAPSHOT_CACHE["data"] is not None and _SNAPSHOT_CACHE["version"] == _CACHE_VERSION and (now - _SNAPSHOT_CACHE["ts"]) < CACHE_TTL_SECONDS:
                    _bump_metric("cache_hits")
                    return _SNAPSHOT_CACHE["data"]
        _bump_metric("cache_misses")
        companies = [hydrate_company(r) for r in conn.execute("SELECT * FROM companies ORDER BY name").fetchall()]
        suppliers = [hydrate_supplier(r) for r in conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall()]
        relationships = [dict(r) for r in conn.execute("SELECT * FROM relationships ORDER BY created_at DESC").fetchall()]
        disruptions = []
        for r in conn.execute("SELECT * FROM disruptions ORDER BY created_at DESC").fetchall():
            d = dict(r)
            try:
                d["affected_materials"] = json.loads(d["affected_materials"] or "[]")
            except Exception:
                d["affected_materials"] = []
            disruptions.append(d)
        enquiries = [dict(r) for r in conn.execute("SELECT * FROM enquiries ORDER BY created_at DESC").fetchall()]
        bundle = (companies, suppliers, relationships, disruptions, enquiries)
        if conn.total_changes == 0:
            with _CACHE_LOCK:
                _SNAPSHOT_CACHE["version"] = _CACHE_VERSION
                _SNAPSHOT_CACHE["ts"] = _time.time()
                _SNAPSHOT_CACHE["data"] = bundle
        return bundle

    def _enrich_disruption(self, d, companies_by_id, suppliers_by_id, relationships, all_suppliers):
        comp = companies_by_id.get(d["company_id"])
        sup = suppliers_by_id.get(d["supplier_id"])
        res = dict(d)
        res["company_name"] = comp["name"] if comp else d["company_id"]
        res["company_location"] = comp["location"] if comp else None
        res["supplier_name"] = sup["name"] if sup else d["supplier_id"]
        res["supplier_location"] = sup["location"] if sup else None
        res["supplier_status"] = sup["operational_status"] if sup else "unknown"
        if d.get("selected_alternative_id"):
            alt = suppliers_by_id.get(d["selected_alternative_id"])
            res["selected_alternative_name"] = alt["name"] if alt else d["selected_alternative_id"]
        else:
            res["selected_alternative_name"] = None
        if sup:
            crit = compute_supplier_criticality(sup, relationships, all_suppliers, companies_by_id)
            res["criticality_level"] = crit["level"]
            res["criticality_score"] = crit["criticality_score"]
            res["dependent_companies_count"] = crit["dependent_companies_count"]
        return res

    # ------------------------------------------------------------------
    # API Routes
    # ------------------------------------------------------------------
    def _route_api(self, conn, method: str, path: str, qs: dict):
        # Health (with DB ping, uptime, queue & concurrency status)
        if path == "/api/health" and method == "GET":
            try:
                conn.execute("SELECT 1").fetchone()
                db_ok = True
            except Exception:
                db_ok = False
            with _METRICS_LOCK:
                inflight = _METRICS["inflight"]
            self._send_json({
                "status": "ok" if db_ok else "degraded",
                "service": "LIFELINE GRAPH API",
                "version": "4.1.0",
                "sample_data_mode": True,
                "db_ok": db_ok,
                "uptime_sec": round(_time.time() - _STARTED_AT, 1),
                "inflight_requests": inflight,
                "max_concurrent": MAX_CONCURRENT_REQUESTS,
                "queue_size": REQUEST_QUEUE_SIZE,
            }, 200 if db_ok else 503)
            return

        # Admin-only live performance & queue diagnostics
        if path == "/api/diagnostics/perf" and method == "GET":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            from database import DB_PATH
            db_bytes = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
            wal_path = DB_PATH + "-wal"
            wal_bytes = os.path.getsize(wal_path) if os.path.exists(wal_path) else 0
            with _METRICS_LOCK:
                m = dict(_METRICS)
            reqs = max(1, m["total_requests"])
            lookups = max(1, m["cache_hits"] + m["cache_misses"])
            self._send_json({
                "uptime_sec": round(_time.time() - _STARTED_AT, 1),
                "requests": {
                    "total": m["total_requests"],
                    "inflight": m["inflight"],
                    "peak_inflight": m["peak_inflight"],
                    "errors_5xx": m["errors_5xx"],
                    "rejected_503": m["rejected_503"],
                    "slow_gt_300ms": m["slow_requests"],
                    "avg_latency_ms": round(m["total_latency_ms"] / reqs, 2),
                },
                "cache": {
                    "version": _CACHE_VERSION,
                    "ttl_sec": CACHE_TTL_SECONDS,
                    "hits": m["cache_hits"],
                    "misses": m["cache_misses"],
                    "hit_rate_pct": round((m["cache_hits"] / lookups) * 100.0, 1),
                    "compute_entries": len(_COMPUTE_CACHE),
                    "static_entries": len(_STATIC_CACHE),
                },
                "concurrency": {
                    "max_concurrent": MAX_CONCURRENT_REQUESTS,
                    "queue_size": REQUEST_QUEUE_SIZE,
                    "socket_timeout_sec": SOCKET_TIMEOUT_SECONDS,
                    "max_body_bytes": MAX_BODY_BYTES,
                },
                "database": {
                    "path": os.path.basename(DB_PATH),
                    "size_kb": round(db_bytes / 1024.0, 1),
                    "wal_size_kb": round(wal_bytes / 1024.0, 1),
                },
                "last_cleanup_at": m["last_cleanup_at"],
            })
            return

        # Public read-only synthetic demo map preview (no private user/email/enquiry data exposed)
        if path == "/api/public/network-preview" and method == "GET":
            comps = [
                dict(r) for r in conn.execute(
                    "SELECT id, name, industry, location, country, latitude, longitude FROM companies WHERE is_demo = 1"
                ).fetchall()
            ]
            sups = [
                dict(r) for r in conn.execute(
                    "SELECT id, name, material_category, location, country, latitude, longitude, operational_status FROM suppliers WHERE is_demo = 1"
                ).fetchall()
            ]
            demo_cids = {c["id"] for c in comps}
            demo_sids = {s["id"] for s in sups}
            links = [
                dict(r) for r in conn.execute(
                    "SELECT company_id, supplier_id, material_name, status, dependency_pct FROM relationships"
                ).fetchall()
                if r["company_id"] in demo_cids and r["supplier_id"] in demo_sids
            ]
            self._send_json({
                "counts": {
                    "companies": len(comps),
                    "suppliers": len(sups),
                    "connections": len(links),
                    "countries": len({x["country"] for x in comps + sups if x.get("country")}),
                },
                "companies": comps,
                "suppliers": sups,
                "links": links,
                "sample_data_only": True,
            })
            return

        # ---------------- AUTH ----------------
        if path == "/api/auth/login" and method == "POST":
            body = self._read_json()
            email = (body.get("email") or "").strip().lower()
            password = body.get("password") or ""
            expected_role = (body.get("expected_role") or "").strip().lower()
            client_ip = self.client_address[0] if self.client_address else "unknown"

            if not email or not password:
                self._send_json({"error": "Email and password are required."}, 400)
                return
            if not EMAIL_RE.match(email):
                self._send_json({"error": "Please enter a valid email address (e.g. name@company.com)."}, 400)
                return
            wait_s = _check_rate_limit(client_ip, email)
            if wait_s:
                self._send_json({"error": f"Too many failed sign-in attempts. Please wait {wait_s} seconds and try again."}, 429)
                return

            row = conn.execute("SELECT * FROM users WHERE LOWER(email) = ?", (email,)).fetchone()
            if not row or not verify_password(password, row["password_hash"]):
                _record_login_fail(client_ip, email)
                self._send_json({"error": "Invalid email or password. Use 'Forgot password?' below to reset your credentials."}, 401)
                return
            if expected_role and row["role"] != expected_role:
                self._send_json({
                    "error": f"This account is registered under the '{row['role'].title()}' role, not '{expected_role.title()}'. Please sign in via the {row['role'].title()} Portal.",
                    "actual_role": row["role"],
                }, 403)
                return

            _clear_login_fails(client_ip, email)
            token = self._create_session(conn, row["id"])
            user = {
                "id": row["id"], "email": row["email"], "full_name": row["full_name"],
                "role": row["role"], "entity_id": row["entity_id"], "is_demo": bool(row["is_demo"]),
            }
            log_audit(conn, user, "LOGIN", "user", row["id"], f"Authenticated sign-in as {row['role']}.")
            conn.commit()
            self._send_json({"token": token, "user": user})
            return

        if path == "/api/auth/demo-login" and method == "POST":
            if not ALLOW_DEMO_LOGIN:
                self._send_json(
                    {"error": "Passwordless demo login is disabled for security. Please sign in with your email and password."},
                    403,
                )
                return
            body = self._read_json()
            role = (body.get("role") or "company").lower()
            role_email = {
                "admin": os.environ.get("ADMIN_EMAIL", "admin@lifelinegraph.demo"),
                "company": "apex@lifelinegraph.demo",
                "supplier": "bharat@lifelinegraph.demo",
            }.get(role)
            if not role_email:
                self._send_json({"error": "Invalid demo role"}, 400)
                return
            row = conn.execute("SELECT * FROM users WHERE LOWER(email) = ?", (role_email.lower(),)).fetchone()
            if not row:
                self._send_json({"error": "Demo account missing"}, 404)
                return
            token = self._create_session(conn, row["id"])
            user = {
                "id": row["id"], "email": row["email"], "full_name": row["full_name"],
                "role": row["role"], "entity_id": row["entity_id"], "is_demo": True,
            }
            log_audit(conn, user, "DEMO_LOGIN", "user", row["id"], f"Demo quick-access session started as {role}.")
            conn.commit()
            self._send_json({"token": token, "user": user})
            return

        if path == "/api/auth/forgot-password" and method == "POST":
            body = self._read_json()
            email = (body.get("email") or "").strip().lower()
            client_ip = self.client_address[0] if self.client_address else "unknown"
            if not email or not EMAIL_RE.match(email):
                self._send_json({"error": "Please enter a valid email address."}, 400)
                return
            wait_s = _check_reset_rate_limit(client_ip, email)
            if wait_s:
                self._send_json({"error": f"Too many reset requests. Please wait {wait_s} seconds before trying again."}, 429)
                return

            # Prune expired reset tokens cleanly
            now = utc_now()
            conn.execute("DELETE FROM password_reset_tokens WHERE expires_at < ? OR used = 1", (now,))
            row = conn.execute("SELECT id, email, full_name, role FROM users WHERE LOWER(email) = ?", (email,)).fetchone()
            is_local_direct = client_ip in ("127.0.0.1", "::1") and not self.headers.get("X-Forwarded-For")
            resp_payload: Dict[str, Any] = {
                "ok": True,
                "message": "If an account exists for that email, a one-time password reset code (valid 15 minutes) has been issued.",
            }
            if row:
                # Invalidate any earlier unused tokens for this user
                conn.execute("UPDATE password_reset_tokens SET used = 1 WHERE user_id = ? AND used = 0", (row["id"],))
                raw_code = f"{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
                token_hash = _hash_reset_token(raw_code)
                expires = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
                rid = gen_id("RST")
                conn.execute(
                    "INSERT INTO password_reset_tokens (id, user_id, token_hash, expires_at, used, requested_ip, created_at) VALUES (?,?,?,?,?,?,?)",
                    (rid, row["id"], token_hash, expires, 0, client_ip, now),
                )
                sent_email = False
                try:
                    sent_email = _send_reset_email(row["email"], row["full_name"], raw_code)
                except Exception as mail_err:
                    print(f"[LIFELINE] SMTP send error: {mail_err}")
                log_audit(conn, None, "FORGOT_PASSWORD_REQUEST", "user", row["id"], f"Reset token issued (email_sent={sent_email}) from {client_ip}.")
                conn.commit()
                if sent_email:
                    resp_payload["delivery"] = "email"
                elif ALLOW_DEV_RESET_PREVIEW or is_local_direct:
                    resp_payload["delivery"] = "local_preview"
                    resp_payload["dev_preview_code"] = raw_code
                    resp_payload["message"] = "SMTP is not configured on this local server. Use the one-time reset code below (expires in 15 minutes)."
                else:
                    resp_payload["delivery"] = "admin_assisted"
                    resp_payload["message"] = "Email delivery (SMTP) is not configured on this server. A reset request has been logged — please ask your Organization Administrator to reset your password under Settings → User & Access Management."
            else:
                conn.commit()
            self._send_json(resp_payload)
            return

        if path == "/api/auth/reset-password" and method == "POST":
            body = self._read_json()
            email = (body.get("email") or "").strip().lower()
            code = (body.get("token") or body.get("code") or "").strip().upper()
            new_pw = body.get("new_password") or ""
            client_ip = self.client_address[0] if self.client_address else "unknown"
            if not email or not EMAIL_RE.match(email):
                self._send_json({"error": "Please enter a valid email address."}, 400)
                return
            if not code:
                self._send_json({"error": "Reset code is required."}, 400)
                return
            if len(new_pw) < 8:
                self._send_json({"error": "New password must be at least 8 characters long."}, 400)
                return
            user_row = conn.execute("SELECT id, email, full_name, role FROM users WHERE LOWER(email) = ?", (email,)).fetchone()
            if not user_row:
                self._send_json({"error": "Invalid or expired reset code."}, 400)
                return
            tok_row = conn.execute(
                "SELECT * FROM password_reset_tokens WHERE user_id = ? AND used = 0 ORDER BY created_at DESC LIMIT 1",
                (user_row["id"],),
            ).fetchone()
            if not tok_row or tok_row["expires_at"] < utc_now():
                self._send_json({"error": "Reset code is invalid or expired. Please request a new code."}, 400)
                return
            if not hmac.compare_digest(_hash_reset_token(code), tok_row["token_hash"]):
                self._send_json({"error": "Reset code is incorrect. Please check and try again."}, 400)
                return
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_pw), user_row["id"]))
            conn.execute("UPDATE password_reset_tokens SET used = 1 WHERE user_id = ?", (user_row["id"],))
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_row["id"],))
            _clear_login_fails(client_ip, email)
            log_audit(conn, {"id": user_row["id"], "full_name": user_row["full_name"], "role": user_row["role"]}, "RESET_PASSWORD", "user", user_row["id"], "Password reset completed via one-time token; all sessions revoked.")
            conn.commit()
            self._send_json({"ok": True, "message": "Password reset successfully! Please sign in with your new password."})
            return

        if path == "/api/admin/users" and method == "GET":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            rows = [
                dict(r) for r in conn.execute(
                    "SELECT id, email, full_name, role, entity_id, is_demo, created_at FROM users ORDER BY role, email"
                ).fetchall()
            ]
            self._send_json({"users": rows})
            return

        if path == "/api/admin/reset-user-password" and method == "POST":
            admin = self._require_auth(conn, ["admin"])
            if not admin:
                return
            body = self._read_json()
            target_uid = (body.get("user_id") or "").strip()
            new_pw = body.get("new_password") or ""
            if not target_uid or len(new_pw) < 8:
                self._send_json({"error": "user_id and new_password (min 8 characters) are required."}, 400)
                return
            trow = conn.execute("SELECT id, email FROM users WHERE id = ?", (target_uid,)).fetchone()
            if not trow:
                self._send_json({"error": "User account not found."}, 404)
                return
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_pw), target_uid))
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (target_uid,))
            conn.execute("UPDATE password_reset_tokens SET used = 1 WHERE user_id = ?", (target_uid,))
            log_audit(conn, admin, "ADMIN_RESET_PASSWORD", "user", target_uid, f"Administrator reset password for {trow['email']}; active sessions revoked.")
            conn.commit()
            self._send_json({"ok": True, "message": f"Password updated for {trow['email']}. All previous sessions revoked."})
            return

        if path == "/api/auth/change-password" and method == "POST":
            user = self._require_auth(conn)
            if not user:
                return
            body = self._read_json()
            current_pw = body.get("current_password") or ""
            new_pw = body.get("new_password") or ""
            if len(new_pw) < 8:
                self._send_json({"error": "New password must be at least 8 characters long."}, 400)
                return
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
            if not row or not verify_password(current_pw, row["password_hash"]):
                self._send_json({"error": "Current password is incorrect."}, 401)
                return
            auth_hdr = self.headers.get("Authorization") or ""
            curr_token = auth_hdr[7:].strip() if auth_hdr.lower().startswith("bearer ") else ""
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_pw), user["id"]))
            # Revoke all OTHER active sessions for this account
            conn.execute("DELETE FROM sessions WHERE user_id = ? AND token != ?", (user["id"], curr_token))
            log_audit(conn, user, "CHANGE_PASSWORD", "user", user["id"], "User rotated their account password; other sessions revoked.")
            conn.commit()
            self._send_json({"ok": True, "message": "Password updated and other active sessions revoked."})
            return

        if path == "/api/auth/register" and method == "POST":
            body = self._read_json()
            email = (body.get("email") or "").strip().lower()
            password = body.get("password") or ""
            full_name = (body.get("full_name") or "").strip()
            role = (body.get("role") or "company").lower()
            if role not in ("company", "supplier"):
                self._send_json({"error": "Public registration is allowed for company or supplier roles only."}, 400)
                return
            if not email or not EMAIL_RE.match(email) or not password or len(password) < 8 or not full_name:
                self._send_json({"error": "Full name, valid email address, and password (min 8 characters) are required."}, 400)
                return
            if conn.execute("SELECT id FROM users WHERE LOWER(email) = ?", (email,)).fetchone():
                self._send_json({"error": "An account with this email already exists."}, 409)
                return

            entity_id = None
            now = utc_now()
            if role == "company":
                entity_id = gen_id("COMP")
                code = body.get("code") or f"CMP-{secrets.token_hex(2).upper()}"
                mats = body.get("required_materials") or []
                if isinstance(mats, str):
                    mats = [m.strip() for m in mats.split(",") if m.strip()]
                conn.execute(
                    """INSERT INTO companies (
                        id, company_code, name, industry, description, location, country, latitude, longitude,
                        required_materials, required_components, monthly_requirements, production_dependency,
                        contact_name, contact_email, contact_phone, verification_status, is_demo, created_at, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        entity_id, code, body.get("org_name") or full_name, body.get("industry") or "Manufacturing",
                        body.get("description") or "Newly registered company (pending verification).",
                        body.get("location") or "Pune, India", body.get("country") or "India",
                        float(body.get("latitude") or 18.5204), float(body.get("longitude") or 73.8567),
                        json.dumps(mats), json.dumps(body.get("required_components") or []),
                        json.dumps(body.get("monthly_requirements") or {}),
                        body.get("production_dependency") or "Not specified yet",
                        full_name, email, body.get("phone") or "", "pending", 0, now, now,
                    ),
                )
            else:
                entity_id = gen_id("SUP")
                code = body.get("code") or f"SUP-{secrets.token_hex(2).upper()}"
                prods = body.get("products") or []
                if isinstance(prods, str):
                    prods = [p.strip() for p in prods.split(",") if p.strip()]
                certs = body.get("certifications") or []
                if isinstance(certs, str):
                    certs = [c.strip() for c in certs.split(",") if c.strip()]
                conn.execute(
                    """INSERT INTO suppliers (
                        id, supplier_code, name, industry, description, products, material_category, specifications,
                        production_capacity, monthly_supply_capacity, available_inventory, capacity_unit,
                        location, country, latitude, longitude, delivery_radius_km, certifications,
                        lead_time_days, reliability_score, contact_name, contact_email, contact_phone,
                        operational_status, verification_status, is_demo, created_at, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        entity_id, code, body.get("org_name") or full_name, body.get("industry") or "Manufacturing Supply",
                        body.get("description") or "Newly registered supplier (pending verification).",
                        json.dumps(prods), body.get("material_category") or "General Components",
                        json.dumps(body.get("specifications") or {}),
                        float(body["production_capacity"]) if body.get("production_capacity") not in (None, "") else None,
                        float(body["monthly_supply_capacity"]) if body.get("monthly_supply_capacity") not in (None, "") else None,
                        float(body["available_inventory"]) if body.get("available_inventory") not in (None, "") else None,
                        body.get("capacity_unit") or "units/mo",
                        body.get("location") or "Mumbai, India", body.get("country") or "India",
                        float(body.get("latitude") or 19.0760), float(body.get("longitude") or 72.8777),
                        float(body["delivery_radius_km"]) if body.get("delivery_radius_km") not in (None, "") else 1500.0,
                        json.dumps(certs),
                        int(body["lead_time_days"]) if body.get("lead_time_days") not in (None, "") else None,
                        None,  # Never invent reliability score for new supplier!
                        full_name, email, body.get("phone") or "", "active", "pending", 0, now, now,
                    ),
                )

            uid = gen_id("USR")
            conn.execute(
                "INSERT INTO users (id, email, password_hash, full_name, role, entity_id, is_demo, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (uid, email, hash_password(password), full_name, role, entity_id, 0, now),
            )
            token = self._create_session(conn, uid)
            user = {"id": uid, "email": email, "full_name": full_name, "role": role, "entity_id": entity_id, "is_demo": False}
            log_audit(conn, user, "REGISTER", role, entity_id, f"Registered new {role}: {body.get('org_name') or full_name} (pending verification).")
            conn.commit()
            self._send_json({"token": token, "user": user, "entity_id": entity_id}, 201)
            return

        if path == "/api/auth/me" and method == "GET":
            user = self._get_auth_user(conn)
            if not user:
                self._send_json({"user": None})
                return
            self._send_json({"user": user})
            return

        if path == "/api/auth/logout" and method == "POST":
            auth = self.headers.get("Authorization") or ""
            if auth.lower().startswith("bearer "):
                conn.execute("DELETE FROM sessions WHERE token = ?", (auth[7:].strip(),))
                conn.commit()
            self._send_json({"ok": True})
            return

        # ---------------- OVERVIEW / DASHBOARD STATS ----------------
        if path == "/api/overview" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            ck = f"overview:{user['role']}:{user.get('entity_id') or ''}"
            cached = _cache_get(ck)
            if cached is not None:
                self._send_json(cached)
                return
            companies, suppliers, relationships, disruptions, enquiries = self._load_all(conn)
            companies_by_id = {c["id"]: c for c in companies}
            suppliers_by_id = {s["id"]: s for s in suppliers}
            crit_key = "crit_list:all"
            crit_list = _cache_get(crit_key)
            if crit_list is None:
                crit_list = sorted(
                    [compute_supplier_criticality(s, relationships, suppliers, companies_by_id) for s in suppliers],
                    key=lambda x: -x["criticality_score"],
                )
                _cache_set(crit_key, crit_list)
            critical_suppliers = [c for c in crit_list if c["tier"] in ("very_high", "high")]
            scoped_cid = user["entity_id"] if user["role"] == "company" else None
            vuln_key = f"vuln:{scoped_cid or 'network'}"
            vuln = _cache_get(vuln_key)
            if vuln is None:
                vuln = compute_vulnerability_report(companies, suppliers, relationships, disruptions, company_id=scoped_cid)
                _cache_set(vuln_key, vuln)
            if user["role"] == "admin":
                dupes = _cache_get("dupes:all")
                if dupes is None:
                    dupes = detect_duplicates(suppliers)
                    _cache_set("dupes:all", dupes)
                recent_logs = [dict(r) for r in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 12").fetchall()]
            else:
                dupes = []
                recent_logs = []
            pending_c = sum(1 for c in companies if c["verification_status"] == "pending")
            pending_s = sum(1 for s in suppliers if s["verification_status"] == "pending")
            open_disruptions = [
                self._enrich_disruption(d, companies_by_id, suppliers_by_id, relationships, suppliers)
                for d in disruptions
                if d["status"] != "resolved" and (user["role"] == "admin" or (user["role"] == "company" and d["company_id"] == user["entity_id"]) or (user["role"] == "supplier" and d["supplier_id"] == user["entity_id"]))
            ]
            scoped_enqs = [
                e for e in enquiries
                if e["status"] in ("pending", "reviewed", "quoted") and (
                    user["role"] == "admin"
                    or (user["role"] == "company" and e["company_id"] == user["entity_id"])
                    or (user["role"] == "supplier" and e["supplier_id"] == user["entity_id"])
                )
            ]

            payload = {
                "stats": {
                    "total_companies": len(companies),
                    "total_suppliers": len(suppliers),
                    "active_suppliers": sum(1 for s in suppliers if s["operational_status"] == "active"),
                    "limited_suppliers": sum(1 for s in suppliers if s["operational_status"] == "limited"),
                    "inactive_suppliers": sum(1 for s in suppliers if s["operational_status"] == "inactive"),
                    "disrupted_suppliers": sum(1 for s in suppliers if s["operational_status"] == "disrupted"),
                    "verified_suppliers": sum(1 for s in suppliers if s["verification_status"] == "verified"),
                    "critical_suppliers": len(critical_suppliers),
                    "high_risk_suppliers": sum(1 for s in suppliers if s["operational_status"] in ("disrupted", "inactive", "limited")),
                    "pending_verifications": pending_c + pending_s,
                    "pending_companies": pending_c,
                    "pending_suppliers": pending_s,
                    "total_relationships": len(relationships),
                    "active_disruptions": len(open_disruptions),
                    "open_enquiries": len(scoped_enqs),
                    "duplicate_candidates": len(dupes),
                    "vulnerability_score": vuln["vulnerability_score"],
                    "vulnerability_level": vuln["vulnerability_level"],
                },
                "criticality_distribution": vuln["criticality_distribution"],
                "open_disruptions": open_disruptions,
                "recent_activities": recent_logs,
                "top_critical_suppliers": crit_list[:5],
            }
            _cache_set(ck, payload)
            self._send_json(payload)
            return

        # ---------------- COMPANIES ----------------
        if path == "/api/companies" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            q = (self._q(qs, "q") or "").lower().strip()
            industry = (self._q(qs, "industry") or "").lower().strip()
            status = (self._q(qs, "verification_status") or "").lower().strip()
            product = (self._q(qs, "product") or "").lower().strip()
            ref_lat = self._q(qs, "lat")
            ref_lon = self._q(qs, "lon")
            max_dist = self._q(qs, "max_distance_km")

            out = []
            for c in companies:
                if q and q not in f"{c['name']} {c['company_code']} {c['location']} {c['industry']} {' '.join(c['required_materials'])} {' '.join(c['required_components'])}".lower():
                    continue
                if industry and industry not in c["industry"].lower():
                    continue
                if status and c["verification_status"].lower() != status:
                    continue
                if product:
                    all_reqs = " ".join(c["required_materials"] + c["required_components"]).lower()
                    if product not in all_reqs:
                        continue
                dist = None
                if ref_lat and ref_lon:
                    dist = haversine_km(float(ref_lat), float(ref_lon), c["latitude"], c["longitude"])
                    if max_dist and dist > float(max_dist):
                        continue
                crels = [r for r in relationships if r["company_id"] == c["id"]]
                item = dict(c)
                item["distance_km"] = dist
                item["supplier_count"] = len({r["supplier_id"] for r in crels})
                item["single_source_count"] = sum(1 for r in crels if float(r["dependency_pct"]) >= 85)
                item["active_disruptions"] = sum(1 for d in disruptions if d["company_id"] == c["id"] and d["status"] != "resolved")
                out.append(item)
            self._send_json({"companies": out})
            return

        if path == "/api/companies" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            name = (body.get("name") or "").strip()
            if not name:
                self._send_json({"error": "Company name is required."}, 400)
                return
            cid = gen_id("COMP")
            code = (body.get("company_code") or f"CMP-{secrets.token_hex(2).upper()}").strip()
            now = utc_now()
            mats = body.get("required_materials") or []
            if isinstance(mats, str):
                mats = [x.strip() for x in mats.split(",") if x.strip()]
            comps = body.get("required_components") or []
            if isinstance(comps, str):
                comps = [x.strip() for x in comps.split(",") if x.strip()]
            lat = float(body.get("latitude") if body.get("latitude") not in (None, "") else 18.5204)
            lon = float(body.get("longitude") if body.get("longitude") not in (None, "") else 73.8567)
            if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                self._send_json({"error": "Coordinates out of range (latitude -90..90, longitude -180..180)."}, 400)
                return
            ver = body.get("verification_status") if user["role"] == "admin" else "pending"
            conn.execute(
                """INSERT INTO companies (
                    id, company_code, name, industry, description, location, country, latitude, longitude,
                    required_materials, required_components, monthly_requirements, production_dependency,
                    contact_name, contact_email, contact_phone, verification_status, is_demo, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    cid, code, name, body.get("industry") or "Manufacturing",
                    body.get("description") or "", body.get("location") or "", body.get("country") or "India",
                    lat, lon,
                    json.dumps(mats), json.dumps(comps), json.dumps(body.get("monthly_requirements") or {}),
                    body.get("production_dependency") or "",
                    body.get("contact_name") or "", body.get("contact_email") or "", body.get("contact_phone") or "",
                    ver or "pending", 0, now, now,
                ),
            )
            log_audit(conn, user, "CREATE_COMPANY", "company", cid, f"Registered company {name} ({code}).")
            conn.commit()
            row = conn.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
            self._send_json({"company": hydrate_company(row)}, 201)
            return

        m = re.match(r"^/api/companies/([^/]+)$", path)
        if m:
            cid = m.group(1)
            if method == "GET":
                user = self._require_auth(conn)
                if not user:
                    return
                row = conn.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
                if not row:
                    self._send_json({"error": "Company not found"}, 404)
                    return
                comp = hydrate_company(row)
                companies, suppliers, relationships, disruptions, enquiries = self._load_all(conn)
                sup_map = {s["id"]: s for s in suppliers}
                comp_map = {c["id"]: c for c in companies}
                is_owner_or_admin = user["role"] == "admin" or (user["role"] == "company" and user["entity_id"] == cid)
                crels = []
                if is_owner_or_admin:
                    for r in relationships:
                        if r["company_id"] == cid:
                            s = sup_map.get(r["supplier_id"])
                            rr = dict(r)
                            rr["supplier_name"] = s["name"] if s else r["supplier_id"]
                            rr["supplier_status"] = s["operational_status"] if s else "unknown"
                            rr["supplier_location"] = s["location"] if s else ""
                            rr["distance_km"] = haversine_km(comp["latitude"], comp["longitude"], s["latitude"], s["longitude"]) if s else None
                            crels.append(rr)
                vuln = compute_vulnerability_report(companies, suppliers, relationships, disruptions, company_id=cid) if is_owner_or_admin else {"vulnerability_score": 0, "vulnerability_level": "Private"}
                comp_disruptions = [self._enrich_disruption(d, comp_map, sup_map, relationships, suppliers) for d in disruptions if d["company_id"] == cid] if is_owner_or_admin else []
                comp_enquiries = []
                if is_owner_or_admin:
                    for e in enquiries:
                        if e["company_id"] == cid:
                            ee = dict(e)
                            ee["supplier_name"] = sup_map[e["supplier_id"]]["name"] if e["supplier_id"] in sup_map else e["supplier_id"]
                            comp_enquiries.append(ee)
                self._send_json({
                    "company": comp,
                    "relationships": crels,
                    "vulnerability": vuln,
                    "disruptions": comp_disruptions,
                    "enquiries": comp_enquiries,
                })
                return

            if method in ("PUT", "PATCH"):
                user = self._require_auth(conn, ["admin", "company"])
                if not user:
                    return
                if user["role"] == "company" and user["entity_id"] != cid:
                    self._send_json({"error": "Forbidden: cannot modify another company."}, 403)
                    return
                row = conn.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
                if not row:
                    self._send_json({"error": "Company not found"}, 404)
                    return
                existing = hydrate_company(row)
                body = self._read_json()
                lat = float(body.get("latitude", existing["latitude"]) if body.get("latitude") not in (None, "") else existing["latitude"])
                lon = float(body.get("longitude", existing["longitude"]) if body.get("longitude") not in (None, "") else existing["longitude"])
                if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                    self._send_json({"error": "Coordinates out of range."}, 400)
                    return
                fields = {
                    "name": body.get("name", existing["name"]),
                    "industry": body.get("industry", existing["industry"]),
                    "description": body.get("description", existing["description"]),
                    "location": body.get("location", existing["location"]),
                    "country": body.get("country", existing["country"]),
                    "latitude": lat,
                    "longitude": lon,
                    "required_materials": json.dumps(body.get("required_materials", existing["required_materials"]) if isinstance(body.get("required_materials", existing["required_materials"]), list) else [x.strip() for x in str(body["required_materials"]).split(",") if x.strip()]),
                    "required_components": json.dumps(body.get("required_components", existing["required_components"]) if isinstance(body.get("required_components", existing["required_components"]), list) else [x.strip() for x in str(body["required_components"]).split(",") if x.strip()]),
                    "production_dependency": body.get("production_dependency", existing["production_dependency"]),
                    "contact_name": body.get("contact_name", existing["contact_name"]),
                    "contact_email": body.get("contact_email", existing["contact_email"]),
                    "contact_phone": body.get("contact_phone", existing["contact_phone"]),
                    "verification_status": body.get("verification_status", existing["verification_status"]) if user["role"] == "admin" else existing["verification_status"],
                    "updated_at": utc_now(),
                }
                sets = ", ".join(f"{k} = ?" for k in fields)
                conn.execute(f"UPDATE companies SET {sets} WHERE id = ?", list(fields.values()) + [cid])
                log_audit(conn, user, "UPDATE_COMPANY", "company", cid, f"Updated company record {fields['name']}.")
                conn.commit()
                self._send_json({"company": hydrate_company(conn.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone())})
                return

            if method == "DELETE":
                user = self._require_auth(conn, ["admin"])
                if not user:
                    return
                row = conn.execute("SELECT name FROM companies WHERE id = ?", (cid,)).fetchone()
                if not row:
                    self._send_json({"error": "Company not found"}, 404)
                    return
                conn.execute("DELETE FROM companies WHERE id = ?", (cid,))
                log_audit(conn, user, "DELETE_COMPANY", "company", cid, f"Deleted company {row['name']}.")
                conn.commit()
                self._send_json({"ok": True})
                return

        # ---------------- SUPPLIERS ----------------
        if path == "/api/suppliers" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            companies_by_id = {c["id"]: c for c in companies}
            q = (self._q(qs, "q") or "").lower().strip()
            category = (self._q(qs, "category") or "").lower().strip()
            industry = (self._q(qs, "industry") or "").lower().strip()
            country = (self._q(qs, "country") or "").lower().strip()
            op_status = (self._q(qs, "operational_status") or "").lower().strip()
            ver_status = (self._q(qs, "verification_status") or "").lower().strip()
            cert = (self._q(qs, "certification") or "").lower().strip()
            max_lt = self._q(qs, "max_lead_time")
            min_cap = self._q(qs, "min_capacity")
            in_stock_only = parse_bool(self._q(qs, "in_stock_only"))
            ref_lat = self._q(qs, "lat")
            ref_lon = self._q(qs, "lon")
            max_dist = self._q(qs, "max_distance_km")

            out = []
            for s in suppliers:
                hay = f"{s['name']} {s['supplier_code']} {s['material_category']} {s['industry']} {s['location']} {s['country']} {' '.join(s['products'])} {json.dumps(s['specifications'])}".lower()
                if q and q not in hay:
                    continue
                if category and category not in s["material_category"].lower():
                    continue
                if industry and industry not in s["industry"].lower():
                    continue
                if country and country not in s["country"].lower() and country not in s["location"].lower():
                    continue
                if op_status and s["operational_status"].lower() != op_status:
                    continue
                if ver_status and s["verification_status"].lower() != ver_status:
                    continue
                if cert and not any(cert in c.lower() for c in s["certifications"]):
                    continue
                if max_lt and (s["lead_time_days"] is None or s["lead_time_days"] > float(max_lt)):
                    continue
                if min_cap and (s["monthly_supply_capacity"] is None or s["monthly_supply_capacity"] < float(min_cap)):
                    continue
                if in_stock_only and (s["available_inventory"] is None or s["available_inventory"] <= 0):
                    continue
                dist = None
                if ref_lat and ref_lon:
                    dist = haversine_km(float(ref_lat), float(ref_lon), s["latitude"], s["longitude"])
                    if max_dist and dist > float(max_dist):
                        continue
                crit = compute_supplier_criticality(s, relationships, suppliers, companies_by_id)
                item = dict(s)
                item["distance_km"] = dist
                item["criticality_score"] = crit["criticality_score"]
                item["criticality_level"] = crit["level"]
                item["criticality_tier"] = crit["tier"]
                item["dependent_companies_count"] = crit["dependent_companies_count"]
                out.append(item)
            self._send_json({"suppliers": out})
            return

        if path == "/api/suppliers" and method == "POST":
            user = self._require_auth(conn, ["admin", "supplier"])
            if not user:
                return
            body = self._read_json()
            name = (body.get("name") or "").strip()
            if not name:
                self._send_json({"error": "Supplier name is required."}, 400)
                return
            sid = gen_id("SUP")
            code = (body.get("supplier_code") or f"SUP-{secrets.token_hex(2).upper()}").strip()
            now = utc_now()
            prods = body.get("products") or []
            if isinstance(prods, str):
                prods = [x.strip() for x in prods.split(",") if x.strip()]
            certs = body.get("certifications") or []
            if isinstance(certs, str):
                certs = [x.strip() for x in certs.split(",") if x.strip()]
            specs = body.get("specifications") or {}
            if isinstance(specs, str):
                try:
                    specs = json.loads(specs)
                except Exception:
                    specs = {"notes": specs}
            lat = float(body.get("latitude") if body.get("latitude") not in (None, "") else 19.0760)
            lon = float(body.get("longitude") if body.get("longitude") not in (None, "") else 72.8777)
            if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                self._send_json({"error": "Coordinates out of range (latitude -90..90, longitude -180..180)."}, 400)
                return
            ver = body.get("verification_status") if user["role"] == "admin" else "pending"
            conn.execute(
                """INSERT INTO suppliers (
                    id, supplier_code, name, industry, description, products, material_category, specifications,
                    production_capacity, monthly_supply_capacity, available_inventory, capacity_unit,
                    location, country, latitude, longitude, delivery_radius_km, certifications,
                    lead_time_days, reliability_score, contact_name, contact_email, contact_phone,
                    operational_status, verification_status, is_demo, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    sid, code, name, body.get("industry") or "Specialty Supply",
                    body.get("description") or "", json.dumps(prods),
                    body.get("material_category") or "General Components", json.dumps(specs),
                    float(body["production_capacity"]) if body.get("production_capacity") not in (None, "") else None,
                    float(body["monthly_supply_capacity"]) if body.get("monthly_supply_capacity") not in (None, "") else None,
                    float(body["available_inventory"]) if body.get("available_inventory") not in (None, "") else None,
                    body.get("capacity_unit") or "units/mo",
                    body.get("location") or "", body.get("country") or "India",
                    lat, lon,
                    float(body["delivery_radius_km"]) if body.get("delivery_radius_km") not in (None, "") else None,
                    json.dumps(certs),
                    int(body["lead_time_days"]) if body.get("lead_time_days") not in (None, "") else None,
                    float(body["reliability_score"]) if body.get("reliability_score") not in (None, "") else None,
                    body.get("contact_name") or "", body.get("contact_email") or "", body.get("contact_phone") or "",
                    body.get("operational_status") or "active", ver or "pending", 0, now, now,
                ),
            )
            log_audit(conn, user, "CREATE_SUPPLIER", "supplier", sid, f"Registered supplier {name} ({code}).")
            conn.commit()
            self._send_json({"supplier": hydrate_supplier(conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone())}, 201)
            return

        m = re.match(r"^/api/suppliers/([^/]+)$", path)
        if m:
            sid = m.group(1)
            if method == "GET":
                user = self._require_auth(conn)
                if not user:
                    return
                row = conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone()
                if not row:
                    self._send_json({"error": "Supplier not found"}, 404)
                    return
                sup = hydrate_supplier(row)
                companies, suppliers, relationships, disruptions, enquiries = self._load_all(conn)
                comp_map = {c["id"]: c for c in companies}
                crit = compute_supplier_criticality(sup, relationships, suppliers, comp_map)
                is_owner_or_admin = user["role"] == "admin" or (user["role"] == "supplier" and user["entity_id"] == sid)
                srels = []
                if is_owner_or_admin or user["role"] == "company":
                    for r in relationships:
                        if r["supplier_id"] == sid:
                            if user["role"] == "company" and r["company_id"] != user["entity_id"]:
                                continue
                            rr = dict(r)
                            c = comp_map.get(r["company_id"])
                            rr["company_name"] = c["name"] if c else r["company_id"]
                            rr["company_location"] = c["location"] if c else ""
                            srels.append(rr)
                sup_enq = []
                if is_owner_or_admin:
                    for e in enquiries:
                        if e["supplier_id"] == sid:
                            ee = dict(e)
                            ee["company_name"] = comp_map[e["company_id"]]["name"] if e["company_id"] in comp_map else e["company_id"]
                            sup_enq.append(ee)
                # Also compute alternatives for its top material
                alts = []
                if sup["products"]:
                    ref_comp = comp_map.get(srels[0]["company_id"]) if srels else (companies[0] if companies else None)
                    if ref_comp:
                        alts = find_alternative_suppliers(ref_comp, sup["products"][0], 50.0, suppliers, exclude_supplier_ids={sid})[:5]
                self._send_json({
                    "supplier": sup,
                    "criticality": crit,
                    "relationships": srels,
                    "enquiries": sup_enq,
                    "alternatives": alts,
                })
                return

            if method in ("PUT", "PATCH"):
                user = self._require_auth(conn, ["admin", "supplier"])
                if not user:
                    return
                if user["role"] == "supplier" and user["entity_id"] != sid:
                    self._send_json({"error": "Forbidden: cannot modify another supplier."}, 403)
                    return
                row = conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone()
                if not row:
                    self._send_json({"error": "Supplier not found"}, 404)
                    return
                existing = hydrate_supplier(row)
                body = self._read_json()
                prods = body.get("products", existing["products"])
                if isinstance(prods, str):
                    prods = [x.strip() for x in prods.split(",") if x.strip()]
                certs = body.get("certifications", existing["certifications"])
                if isinstance(certs, str):
                    certs = [x.strip() for x in certs.split(",") if x.strip()]
                lat = float(body.get("latitude", existing["latitude"]) if body.get("latitude") not in (None, "") else existing["latitude"])
                lon = float(body.get("longitude", existing["longitude"]) if body.get("longitude") not in (None, "") else existing["longitude"])
                if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                    self._send_json({"error": "Coordinates out of range."}, 400)
                    return
                specs = body.get("specifications", existing["specifications"])
                if isinstance(specs, str):
                    specs_s = specs.strip()
                    if not specs_s:
                        specs = {}
                    else:
                        try:
                            specs = json.loads(specs_s)
                        except Exception:
                            specs = {"notes": specs_s}
                fields = {
                    "name": body.get("name", existing["name"]),
                    "industry": body.get("industry", existing["industry"]),
                    "description": body.get("description", existing["description"]),
                    "products": json.dumps(prods),
                    "material_category": body.get("material_category", existing["material_category"]),
                    "specifications": json.dumps(specs),
                    "production_capacity": float(body["production_capacity"]) if body.get("production_capacity") not in (None, "") else existing["production_capacity"],
                    "monthly_supply_capacity": float(body["monthly_supply_capacity"]) if body.get("monthly_supply_capacity") not in (None, "") else existing["monthly_supply_capacity"],
                    "available_inventory": float(body["available_inventory"]) if body.get("available_inventory") not in (None, "") else existing["available_inventory"],
                    "capacity_unit": body.get("capacity_unit", existing["capacity_unit"]),
                    "location": body.get("location", existing["location"]),
                    "country": body.get("country", existing["country"]),
                    "latitude": lat,
                    "longitude": lon,
                    "delivery_radius_km": float(body["delivery_radius_km"]) if body.get("delivery_radius_km") not in (None, "") else existing["delivery_radius_km"],
                    "certifications": json.dumps(certs),
                    "lead_time_days": int(body["lead_time_days"]) if body.get("lead_time_days") not in (None, "") else existing["lead_time_days"],
                    "contact_name": body.get("contact_name", existing["contact_name"]),
                    "contact_email": body.get("contact_email", existing["contact_email"]),
                    "contact_phone": body.get("contact_phone", existing["contact_phone"]),
                    "operational_status": body.get("operational_status", existing["operational_status"]),
                    "verification_status": body.get("verification_status", existing["verification_status"]) if user["role"] == "admin" else existing["verification_status"],
                    "updated_at": utc_now(),
                }
                sets = ", ".join(f"{k} = ?" for k in fields)
                conn.execute(f"UPDATE suppliers SET {sets} WHERE id = ?", list(fields.values()) + [sid])
                log_audit(conn, user, "UPDATE_SUPPLIER", "supplier", sid, f"Updated supplier {fields['name']} (status: {fields['operational_status']}).")
                conn.commit()
                self._send_json({"supplier": hydrate_supplier(conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone())})
                return

            if method == "DELETE":
                user = self._require_auth(conn, ["admin"])
                if not user:
                    return
                row = conn.execute("SELECT name FROM suppliers WHERE id = ?", (sid,)).fetchone()
                if not row:
                    self._send_json({"error": "Supplier not found"}, 404)
                    return
                conn.execute("DELETE FROM suppliers WHERE id = ?", (sid,))
                log_audit(conn, user, "DELETE_SUPPLIER", "supplier", sid, f"Deleted supplier {row['name']}.")
                conn.commit()
                self._send_json({"ok": True})
                return

        # ---------------- ADMIN VERIFICATION ----------------
        m = re.match(r"^/api/admin/verify/(company|supplier)/([^/]+)$", path)
        if m and method == "POST":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            etype, eid = m.group(1), m.group(2)
            body = self._read_json()
            status = body.get("status", "verified")
            if status not in ("verified", "rejected", "pending"):
                self._send_json({"error": "Invalid verification status"}, 400)
                return
            table = "companies" if etype == "company" else "suppliers"
            cur = conn.execute(f"UPDATE {table} SET verification_status = ?, updated_at = ? WHERE id = ?", (status, utc_now(), eid))
            if cur.rowcount == 0:
                self._send_json({"error": f"{etype.title()} not found"}, 404)
                return
            log_audit(conn, user, f"VERIFY_{etype.upper()}", etype, eid, f"Set verification status to {status}.")
            conn.commit()
            self._send_json({"ok": True, "id": eid, "verification_status": status})
            return

        if path == "/api/admin/duplicates" and method == "GET":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            _, suppliers, _, _, _ = self._load_all(conn)
            self._send_json({"duplicates": detect_duplicates(suppliers)})
            return

        if path == "/api/admin/import/suppliers" and method == "POST":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            body = self._read_json()
            rows = body.get("records") or []
            csv_text = body.get("csv_text")
            if csv_text and not rows:
                reader = csv.DictReader(io.StringIO(str(csv_text).strip()))
                for r in reader:
                    rows.append({(k or "").strip().lower().replace(" ", "_"): (v or "").strip() for k, v in r.items()})
            imported = 0
            now = utc_now()
            for r in rows:
                name = (r.get("name") or "").strip()
                if not name:
                    continue
                sid = gen_id("SUP")
                code = r.get("supplier_code") or f"SUP-{secrets.token_hex(2).upper()}"
                prods = r.get("products") or []
                if isinstance(prods, str):
                    prods = [x.strip() for x in prods.split(";") if x.strip()]
                certs = r.get("certifications") or []
                if isinstance(certs, str):
                    certs = [x.strip() for x in certs.split(";") if x.strip()]
                conn.execute(
                    """INSERT INTO suppliers (
                        id, supplier_code, name, industry, description, products, material_category, specifications,
                        production_capacity, monthly_supply_capacity, available_inventory, capacity_unit,
                        location, country, latitude, longitude, delivery_radius_km, certifications,
                        lead_time_days, reliability_score, contact_name, contact_email, contact_phone,
                        operational_status, verification_status, is_demo, created_at, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        sid, code, name, r.get("industry") or "Imported Industry",
                        r.get("description") or "Imported via Admin Data Manager",
                        json.dumps(prods), r.get("material_category") or "General",
                        json.dumps(r.get("specifications") or {}),
                        float(r["production_capacity"]) if r.get("production_capacity") not in (None, "") else None,
                        float(r["monthly_supply_capacity"]) if r.get("monthly_supply_capacity") not in (None, "") else None,
                        float(r["available_inventory"]) if r.get("available_inventory") not in (None, "") else None,
                        r.get("capacity_unit") or "units/mo",
                        r.get("location") or "Unknown", r.get("country") or "India",
                        float(r.get("latitude") or 19.076), float(r.get("longitude") or 72.8777),
                        float(r["delivery_radius_km"]) if r.get("delivery_radius_km") not in (None, "") else 1500.0,
                        json.dumps(certs),
                        int(r["lead_time_days"]) if r.get("lead_time_days") not in (None, "") else None,
                        None, r.get("contact_name") or "", r.get("contact_email") or "", r.get("contact_phone") or "",
                        r.get("operational_status") or "active", "pending", 0, now, now,
                    ),
                )
                imported += 1
            log_audit(conn, user, "IMPORT_SUPPLIERS", "supplier", "BATCH", f"Imported {imported} supplier record(s).")
            conn.commit()
            self._send_json({"ok": True, "imported": imported})
            return

        # ---------------- RELATIONSHIPS ----------------
        if path == "/api/relationships" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            cid = self._q(qs, "company_id")
            sid = self._q(qs, "supplier_id")
            if user["role"] == "company":
                cid = user["entity_id"]
            elif user["role"] == "supplier":
                sid = user["entity_id"]
            out = []
            for r in relationships:
                if cid and r["company_id"] != cid:
                    continue
                if sid and r["supplier_id"] != sid:
                    continue
                rr = dict(r)
                c = comp_map.get(r["company_id"])
                s = sup_map.get(r["supplier_id"])
                rr["company_name"] = c["name"] if c else r["company_id"]
                rr["supplier_name"] = s["name"] if s else r["supplier_id"]
                rr["supplier_status"] = s["operational_status"] if s else "unknown"
                rr["supplier_location"] = s["location"] if s else ""
                rr["distance_km"] = haversine_km(c["latitude"], c["longitude"], s["latitude"], s["longitude"]) if (c and s) else None
                # Quick alternative count
                alts = 0
                if c and s:
                    alts = sum(1 for osup in suppliers if osup["id"] != s["id"] and osup["operational_status"] == "active" and any(r["material_name"].lower().split()[0] in p.lower() for p in osup["products"]))
                rr["alternative_count"] = alts
                out.append(rr)
            self._send_json({"relationships": out})
            return

        if path == "/api/relationships" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            rel_cid = user["entity_id"] if user["role"] == "company" else body.get("company_id")
            if not rel_cid or not body.get("supplier_id") or not (body.get("material_name") or "").strip():
                self._send_json({"error": "company_id, supplier_id, and material_name are required."}, 400)
                return
            rid = gen_id("REL")
            conn.execute(
                """INSERT INTO relationships (
                    id, company_id, supplier_id, material_name, material_type, supply_quantity_monthly, unit,
                    dependency_pct, essentiality, switching_difficulty, status, notes, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    rid, rel_cid, body["supplier_id"], body["material_name"].strip(),
                    body.get("material_type") or "raw_material",
                    float(body.get("supply_quantity_monthly") or 50), body.get("unit") or "tons/mo",
                    max(0.0, min(100.0, float(body.get("dependency_pct") if body.get("dependency_pct") not in (None, "") else 100))),
                    body.get("essentiality") or "high",
                    body.get("switching_difficulty") or "medium",
                    body.get("status") or "active",
                    body.get("notes") or "", utc_now(),
                ),
            )
            log_audit(conn, user, "CREATE_RELATIONSHIP", "relationship", rid, f"Linked {body['company_id']} -> {body['supplier_id']} ({body['material_name']}).")
            conn.commit()
            self._send_json({"ok": True, "id": rid}, 201)
            return

        m = re.match(r"^/api/relationships/([^/]+)$", path)
        if m and method in ("PUT", "PATCH"):
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            rid = m.group(1)
            row = conn.execute("SELECT * FROM relationships WHERE id = ?", (rid,)).fetchone()
            if not row:
                self._send_json({"error": "Relationship not found"}, 404)
                return
            existing = dict(row)
            body = self._read_json()
            conn.execute(
                """UPDATE relationships SET material_name=?, material_type=?, supply_quantity_monthly=?, unit=?,
                   dependency_pct=?, essentiality=?, switching_difficulty=?, status=?, notes=? WHERE id=?""",
                (
                    body.get("material_name", existing["material_name"]),
                    body.get("material_type", existing["material_type"]),
                    float(body.get("supply_quantity_monthly") if body.get("supply_quantity_monthly") not in (None, "") else existing["supply_quantity_monthly"]),
                    body.get("unit", existing["unit"]),
                    max(0.0, min(100.0, float(body.get("dependency_pct") if body.get("dependency_pct") not in (None, "") else existing["dependency_pct"]))),
                    body.get("essentiality", existing["essentiality"]),
                    body.get("switching_difficulty", existing["switching_difficulty"]),
                    body.get("status", existing["status"]),
                    body.get("notes", existing["notes"]),
                    rid,
                ),
            )
            log_audit(conn, user, "UPDATE_RELATIONSHIP", "relationship", rid, "Updated supply relationship.")
            conn.commit()
            self._send_json({"ok": True, "id": rid})
            return

        if m and method == "DELETE":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            rid = m.group(1)
            conn.execute("DELETE FROM relationships WHERE id = ?", (rid,))
            log_audit(conn, user, "DELETE_RELATIONSHIP", "relationship", rid, "Removed supply relationship.")
            conn.commit()
            self._send_json({"ok": True})
            return

        # ---------------- MATCHING ENGINE ----------------
        if path == "/api/match" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            company_id = user["entity_id"] if user["role"] == "company" else (body.get("company_id") or "COMP-001")
            company = comp_map.get(company_id) or (companies[0] if companies else None)
            if not company:
                self._send_json({"error": "No companies available"}, 404)
                return
            material = body.get("material_name") or "EV-Grade Silicon Electrical Steel"
            qty = float(body.get("required_qty") or 0)
            exclude = set(body.get("exclude_supplier_ids") or [])
            if body.get("failed_supplier_id"):
                exclude.add(body["failed_supplier_id"])
            max_dist = float(body["max_distance_km"]) if body.get("max_distance_km") not in (None, "") else None
            certs = body.get("required_certs")
            only_verified = bool(body.get("only_verified", False))
            enforce_constraints = bool(body.get("enforce_constraints", False))
            target_spec = body.get("target_spec")

            matches = find_alternative_suppliers(
                company=company,
                material_name=material,
                required_qty=qty,
                all_suppliers=suppliers,
                exclude_supplier_ids=exclude,
                max_distance_km=max_dist,
                required_certs=certs,
                target_spec=target_spec,
                only_verified=only_verified,
                enforce_constraints=enforce_constraints,
            )
            self._send_json({
                "company": {"id": company["id"], "name": company["name"], "location": company["location"], "latitude": company["latitude"], "longitude": company["longitude"]},
                "material_name": material,
                "required_qty": qty or (company["monthly_requirements"].get(material, {}).get("qty") or 50),
                "weights": MATCH_WEIGHTS,
                "enforce_constraints": enforce_constraints,
                "matches": matches,
                "excluded_supplier_ids": sorted(list(exclude)),
            })
            return

        # ---------------- DISRUPTIONS & FLAGSHIP RECOVERY WORKFLOW ----------------
        if path == "/api/disruptions" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            cid = self._q(qs, "company_id")
            if user["role"] == "company":
                cid = user["entity_id"]
            out = [
                self._enrich_disruption(d, comp_map, sup_map, relationships, suppliers)
                for d in disruptions
                if (not cid or d["company_id"] == cid) and (user["role"] != "supplier" or d["supplier_id"] == user["entity_id"])
            ]
            self._send_json({"disruptions": out})
            return

        if path == "/api/disruptions" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            company_id = user["entity_id"] if user["role"] == "company" else (body.get("company_id") or "COMP-001")
            supplier_id = body.get("supplier_id")
            if not supplier_id:
                self._send_json({"error": "supplier_id is required"}, 400)
                return
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            if company_id not in comp_map or supplier_id not in sup_map:
                self._send_json({"error": "Company or supplier not found"}, 404)
                return

            # Find affected relationships & materials
            aff_rels = [r for r in relationships if r["company_id"] == company_id and r["supplier_id"] == supplier_id]
            aff_mats = body.get("affected_materials") or [r["material_name"] for r in aff_rels]
            if not aff_mats:
                aff_mats = sup_map[supplier_id]["products"][:1]
            rel_id = aff_rels[0]["id"] if aff_rels else None

            did = gen_id("DIS")
            now = utc_now()
            reason = body.get("reason") or "Unplanned plant shutdown & logistics disruption (simulated scenario)."
            severity = body.get("severity") or "critical"
            est_days = int(body.get("estimated_duration_days") or 21)

            conn.execute(
                """INSERT INTO disruptions (
                    id, company_id, supplier_id, relationship_id, affected_materials, reason, severity,
                    status, estimated_duration_days, selected_alternative_id, reported_by, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (did, company_id, supplier_id, rel_id, json.dumps(aff_mats), reason, severity, "open", est_days, None, user["id"] if user else "DEMO", now, now),
            )
            conn.execute("UPDATE suppliers SET operational_status = 'disrupted', updated_at = ? WHERE id = ?", (now, supplier_id))
            conn.execute("UPDATE relationships SET status = 'disrupted' WHERE supplier_id = ?", (supplier_id,))
            log_audit(conn, user, "REPORT_DISRUPTION", "disruption", did, f"Reported disruption for {sup_map[supplier_id]['name']} affecting {comp_map[company_id]['name']} ({', '.join(aff_mats)}).")
            conn.commit()

            # Build full immediate analysis payload
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            dis = next(d for d in disruptions if d["id"] == did)
            report = self._build_disruption_report(dis, comp_map, sup_map, relationships, suppliers, disruptions)
            self._send_json({"disruption": report["disruption"], "report": report}, 201)
            return

        if path == "/api/disruptions/reset-demo" and method == "POST":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            conn.execute("UPDATE suppliers SET operational_status = 'active', updated_at = ? WHERE id = 'SUP-001'", (utc_now(),))
            conn.execute("UPDATE relationships SET status = 'active' WHERE supplier_id = 'SUP-001'")
            conn.execute("DELETE FROM relationships WHERE notes LIKE '%[RECOVERY]%'")
            conn.execute("DELETE FROM enquiries WHERE disruption_id IS NOT NULL")
            conn.execute("DELETE FROM disruptions")
            log_audit(conn, user, "RESET_DEMO_SCENARIO", "system", "DEMO", "Reset flagship supplier disruption demo scenario to healthy baseline.")
            conn.commit()
            self._send_json({"ok": True})
            return

        m = re.match(r"^/api/disruptions/([^/]+)/report$", path)
        if m and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            did = m.group(1)
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            dis = next((d for d in disruptions if d["id"] == did), None)
            if not dis:
                self._send_json({"error": "Disruption not found"}, 404)
                return
            if user["role"] == "company" and dis["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden: cannot view another company's disruption report."}, 403)
                return
            if user["role"] == "supplier" and dis["supplier_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden: cannot view this disruption report."}, 403)
                return
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            self._send_json(self._build_disruption_report(dis, comp_map, sup_map, relationships, suppliers, disruptions))
            return

        m = re.match(r"^/api/disruptions/([^/]+)/status$", path)
        if m and method in ("POST", "PATCH"):
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            did = m.group(1)
            body = self._read_json()
            new_status = body.get("status", "recovering")
            alt_id = body.get("selected_alternative_id")
            if new_status not in ("open", "analyzing", "matching", "enquiry_sent", "recovering", "resolved"):
                self._send_json({"error": "Invalid status"}, 400)
                return
            row = conn.execute("SELECT * FROM disruptions WHERE id = ?", (did,)).fetchone()
            if not row:
                self._send_json({"error": "Disruption not found"}, 404)
                return
            if user["role"] == "company" and row["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden: cannot update another company's disruption."}, 403)
                return
            now = utc_now()
            conn.execute(
                "UPDATE disruptions SET status = ?, selected_alternative_id = COALESCE(?, selected_alternative_id), updated_at = ? WHERE id = ?",
                (new_status, alt_id, now, did),
            )
            if new_status == "resolved":
                conn.execute("UPDATE suppliers SET operational_status = 'active', updated_at = ? WHERE id = ?", (now, row["supplier_id"]))
                conn.execute("UPDATE relationships SET status = 'active' WHERE supplier_id = ? AND company_id = ?", (row["supplier_id"], row["company_id"]))
                if alt_id:
                    mats = json.loads(row["affected_materials"] or "[]")
                    mat = mats[0] if mats else "Recovered Material"
                    exists = conn.execute("SELECT id FROM relationships WHERE company_id = ? AND supplier_id = ? AND material_name = ?", (row["company_id"], alt_id, mat)).fetchone()
                    if not exists:
                        conn.execute(
                            """INSERT INTO relationships (id, company_id, supplier_id, material_name, material_type, supply_quantity_monthly, unit, dependency_pct, essentiality, switching_difficulty, status, notes, created_at)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (gen_id("REL"), row["company_id"], alt_id, mat, "raw_material", 80, "tons/mo", 65, "critical", "medium", "active", "[RECOVERY] Activated via LIFELINE GRAPH disruption recovery workflow.", now),
                        )
            log_audit(conn, user, "UPDATE_DISRUPTION", "disruption", did, f"Disruption status transitioned to {new_status.upper()}.")
            conn.commit()
            self._send_json({"ok": True, "id": did, "status": new_status})
            return

        # ---------------- ENQUIRIES & SUPPLIER OPPORTUNITIES ----------------
        if path == "/api/enquiries" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            companies, suppliers, _, _, enquiries = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            cid = self._q(qs, "company_id")
            sid = self._q(qs, "supplier_id")
            did = self._q(qs, "disruption_id")
            if user["role"] == "company":
                cid = user["entity_id"]
            elif user["role"] == "supplier":
                sid = user["entity_id"]
            out = []
            for e in enquiries:
                if cid and e["company_id"] != cid:
                    continue
                if sid and e["supplier_id"] != sid:
                    continue
                if did and e["disruption_id"] != did:
                    continue
                ee = dict(e)
                c = comp_map.get(e["company_id"])
                s = sup_map.get(e["supplier_id"])
                ee["company_name"] = c["name"] if c else e["company_id"]
                ee["company_location"] = c["location"] if c else ""
                ee["supplier_name"] = s["name"] if s else e["supplier_id"]
                ee["supplier_location"] = s["location"] if s else ""
                ee["distance_km"] = haversine_km(c["latitude"], c["longitude"], s["latitude"], s["longitude"]) if (c and s) else None
                out.append(ee)
            self._send_json({"enquiries": out})
            return

        if path == "/api/enquiries" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            eid = gen_id("ENQ")
            now = utc_now()
            cid = user["entity_id"] if user["role"] == "company" else (body.get("company_id") or "COMP-001")
            sid = body.get("supplier_id")
            if not sid or not body.get("material_name"):
                self._send_json({"error": "supplier_id and material_name are required"}, 400)
                return
            dis_id = body.get("disruption_id")
            conn.execute(
                """INSERT INTO enquiries (
                    id, disruption_id, company_id, supplier_id, material_name, required_quantity, unit,
                    target_lead_time_days, message, status, supplier_response, quoted_lead_time_days,
                    quoted_capacity, match_score, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    eid, dis_id, cid, sid, body["material_name"],
                    float(body.get("required_quantity") or 100), body.get("unit") or "tons/mo",
                    int(body.get("target_lead_time_days") or 14),
                    body.get("message") or "Urgent replacement supply enquiry sent via LIFELINE GRAPH.",
                    "pending", None, None, None,
                    float(body["match_score"]) if body.get("match_score") not in (None, "") else None,
                    now, now,
                ),
            )
            if dis_id:
                conn.execute(
                    "UPDATE disruptions SET status = 'enquiry_sent', selected_alternative_id = ?, updated_at = ? WHERE id = ?",
                    (sid, now, dis_id),
                )
            log_audit(conn, user, "SEND_ENQUIRY", "enquiry", eid, f"Company {cid} sent supply enquiry to {sid} for {body['material_name']}.")
            conn.commit()
            self._send_json({"ok": True, "id": eid}, 201)
            return

        m = re.match(r"^/api/enquiries/([^/]+)/respond$", path)
        if m and method == "POST":
            user = self._require_auth(conn, ["admin", "supplier"])
            if not user:
                return
            eid = m.group(1)
            body = self._read_json()
            row = conn.execute("SELECT * FROM enquiries WHERE id = ?", (eid,)).fetchone()
            if not row:
                self._send_json({"error": "Enquiry not found"}, 404)
                return
            if user["role"] == "supplier" and row["supplier_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden: cannot respond to another supplier's enquiry."}, 403)
                return
            new_status = body.get("status") or "accepted"
            if new_status not in ("reviewed", "quoted", "accepted", "declined", "active_supply"):
                self._send_json({"error": "Invalid enquiry status"}, 400)
                return
            now = utc_now()
            conn.execute(
                """UPDATE enquiries SET status = ?, supplier_response = ?, quoted_lead_time_days = ?,
                   quoted_capacity = ?, updated_at = ? WHERE id = ?""",
                (
                    new_status,
                    body.get("supplier_response") or "Confirmed availability and emergency allocation.",
                    int(body["quoted_lead_time_days"]) if body.get("quoted_lead_time_days") not in (None, "") else row["target_lead_time_days"],
                    float(body["quoted_capacity"]) if body.get("quoted_capacity") not in (None, "") else row["required_quantity"],
                    now, eid,
                ),
            )
            # Advance linked disruption automatically when supplier accepts or activates!
            if row["disruption_id"] and new_status in ("quoted", "accepted", "active_supply"):
                dis_status = "recovering" if new_status in ("quoted", "accepted") else "resolved"
                conn.execute(
                    "UPDATE disruptions SET status = ?, selected_alternative_id = ?, updated_at = ? WHERE id = ?",
                    (dis_status, row["supplier_id"], now, row["disruption_id"]),
                )
                if new_status == "active_supply":
                    exists = conn.execute("SELECT id FROM relationships WHERE company_id = ? AND supplier_id = ? AND material_name = ?", (row["company_id"], row["supplier_id"], row["material_name"])).fetchone()
                    if not exists:
                        conn.execute(
                            """INSERT INTO relationships (id, company_id, supplier_id, material_name, material_type, supply_quantity_monthly, unit, dependency_pct, essentiality, switching_difficulty, status, notes, created_at)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (gen_id("REL"), row["company_id"], row["supplier_id"], row["material_name"], "raw_material",
                             float(body.get("quoted_capacity") or row["required_quantity"]), row["unit"], 70, "critical", "medium", "recovering",
                             "[RECOVERY] Activated replacement supplier via enquiry acceptance.", now),
                        )
            log_audit(conn, user, "RESPOND_ENQUIRY", "enquiry", eid, f"Supplier responded with status {new_status.upper()}.")
            conn.commit()
            self._send_json({"ok": True, "id": eid, "status": new_status})
            return

        if path == "/api/opportunities" and method == "GET":
            user = self._require_auth(conn, ["admin", "supplier"])
            if not user:
                return
            sid = user["entity_id"] if user["role"] == "supplier" else (self._q(qs, "supplier_id") or "SUP-006")
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            sup = next((s for s in suppliers if s["id"] == sid), None)
            if not sup:
                self._send_json({"error": "Supplier not found"}, 404)
                return
            opps = []
            for c in companies:
                all_needs = c["required_materials"] + c["required_components"]
                for mat in all_needs:
                    matches = find_alternative_suppliers(c, mat, 0, [sup], min_product_score=50.0)
                    if matches:
                        m0 = matches[0]
                        already_linked = any(r["company_id"] == c["id"] and r["supplier_id"] == sid and r["material_name"] == mat for r in relationships)
                        disrupted_here = any(d["company_id"] == c["id"] and mat in d["affected_materials"] and d["status"] != "resolved" for d in disruptions)
                        req = c["monthly_requirements"].get(mat, {})
                        opps.append({
                            "company_id": c["id"],
                            "company_name": c["name"],
                            "industry": c["industry"],
                            "location": c["location"],
                            "verification_status": c["verification_status"],
                            "material_name": mat,
                            "required_qty": req.get("qty"),
                            "unit": req.get("unit", sup["capacity_unit"]),
                            "required_spec": req.get("spec"),
                            "distance_km": m0["distance_km"],
                            "match_score": m0["match_score"],
                            "suitability": m0["suitability"],
                            "capacity_coverage_pct": m0["capacity_coverage_pct"],
                            "already_linked": already_linked,
                            "urgent_disruption": disrupted_here,
                        })
            opps.sort(key=lambda x: (0 if x["urgent_disruption"] else 1, -x["match_score"]))
            self._send_json({"supplier": {"id": sup["id"], "name": sup["name"]}, "opportunities": opps})
            return

        # ---------------- ENTERPRISE: DEPENDENCY INTELLIGENCE, SIMULATOR, RECOVERY PASSPORT, EVIDENCE, CAPACITY, COMMAND CENTER ----------------
        if path == "/api/enterprise/summary" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            companies, suppliers, relationships, disruptions, enquiries = self._load_all(conn)
            scoped_cid = user["entity_id"] if user["role"] == "company" else None
            passports_q = "SELECT * FROM recovery_passports" + (" WHERE company_id = ?" if scoped_cid else "")
            passports = [dict(r) for r in conn.execute(passports_q, (scoped_cid,) if scoped_cid else ()).fetchall()]
            if user["role"] == "supplier":
                passports = [p for p in passports if p["candidate_supplier_id"] == user["entity_id"]]
            sims_q = "SELECT COUNT(*) FROM simulations" + (" WHERE company_id = ?" if scoped_cid else "")
            sim_count = conn.execute(sims_q, (scoped_cid,) if scoped_cid else ()).fetchone()[0]
            open_tasks = conn.execute(
                "SELECT COUNT(*) FROM recovery_tasks WHERE status != 'done'" + (" AND company_id = ?" if scoped_cid else ""),
                (scoped_cid,) if scoped_cid else (),
            ).fetchone()[0]
            cap_count = conn.execute("SELECT COUNT(*) FROM capacity_offers WHERE visibility = 'network'").fetchone()[0]
            unver_ev = conn.execute("SELECT COUNT(*) FROM supplier_evidence WHERE verification_status = 'pending'").fetchone()[0]
            self._send_json({
                "recovery_passports_count": len(passports),
                "approved_passports_count": sum(1 for p in passports if p["overall_status"] == "buyer_approved"),
                "simulations_count": sim_count,
                "open_tasks_count": open_tasks,
                "capacity_offers_count": cap_count,
                "pending_evidence_count": unver_ev,
                "scenario_types": SCENARIO_TYPES,
            })
            return

        # Dependency Intelligence (separated risk dimensions)
        m = re.match(r"^/api/dependencies/(supplier|company)/([^/]+)$", path)
        if m and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            etype, eid = m.group(1), m.group(2)
            if etype == "company" and user["role"] == "company" and user["entity_id"] != eid:
                self._send_json({"error": "Forbidden: cannot inspect another organization's private dependency tree."}, 403)
                return
            if etype == "company" and user["role"] == "supplier":
                self._send_json({"error": "Forbidden: suppliers cannot access organization dependency trees."}, 403)
                return
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            sub_tier = [dict(r) for r in conn.execute("SELECT * FROM sub_tier_links").fetchall()]
            evs = [dict(r) for r in conn.execute("SELECT * FROM supplier_evidence").fetchall()]
            res = compute_dependency_intelligence(etype, eid, companies, suppliers, relationships, sub_tier, evs)
            if "error" in res:
                self._send_json(res, 404)
                return
            self._send_json(res)
            return

        # Disruption Simulator
        if path == "/api/simulations" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            if user["role"] == "company":
                rows = conn.execute("SELECT * FROM simulations WHERE company_id = ? ORDER BY created_at DESC LIMIT 50", (user["entity_id"],)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM simulations ORDER BY created_at DESC LIMIT 50").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["parameters"] = json.loads(d.pop("parameters_json") or "{}")
                d["impact"] = json.loads(d.pop("impact_json") or "{}")
                d["assumptions"] = json.loads(d.pop("assumptions_json") or "[]")
                d["is_synthetic"] = bool(d["is_synthetic"])
                out.append(d)
            self._send_json({"simulations": out, "scenario_types": SCENARIO_TYPES})
            return

        if path == "/api/simulations/run" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            cid = user["entity_id"] if user["role"] == "company" else (body.get("company_id") or "COMP-001")
            comp = comp_map.get(cid)
            if not comp:
                self._send_json({"error": "Company not found"}, 404)
                return
            target_sid = body.get("target_supplier_id")
            if not target_sid:
                self._send_json({"error": "target_supplier_id is required"}, 400)
                return
            sub_tier = [dict(r) for r in conn.execute("SELECT * FROM sub_tier_links").fetchall()]
            impact = run_disruption_simulation(
                company=comp,
                scenario_type=body.get("scenario_type") or "supplier_unavailable",
                target_supplier_id=target_sid,
                severity_pct=float(body.get("severity_pct") if body.get("severity_pct") not in (None, "") else 100),
                delay_days=int(body.get("delay_days") if body.get("delay_days") not in (None, "") else 0),
                companies=companies,
                suppliers=suppliers,
                relationships=relationships,
                sub_tier_links=sub_tier,
            )
            sim_id = gen_id("SIM")
            now = utc_now()
            title = (body.get("title") or f"{impact['scenario_label']} — {impact['target_supplier']['name']}").strip()
            params = {
                "scenario_type": impact["scenario_type"],
                "target_supplier_id": target_sid,
                "severity_pct": float(body.get("severity_pct") if body.get("severity_pct") not in (None, "") else 100),
                "delay_days": int(body.get("delay_days") if body.get("delay_days") not in (None, "") else 0),
            }
            conn.execute(
                """INSERT INTO simulations (id, company_id, title, scenario_type, target_entity_type, target_entity_id,
                   affected_material, parameters_json, impact_json, assumptions_json, is_synthetic, created_by, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    sim_id, cid, title, impact["scenario_type"], "supplier", target_sid,
                    impact["affected_components"][0]["material_name"] if impact["affected_components"] else "",
                    json.dumps(params), json.dumps(impact), json.dumps(impact["assumptions"]), 1, user["id"], now,
                ),
            )
            log_audit(conn, user, "RUN_SIMULATION", "simulation", sim_id, f"Saved hypothetical simulation '{title}'.")
            conn.commit()
            self._send_json({"id": sim_id, "title": title, "impact": impact, "created_at": now}, 201)
            return

        # Promote simulation to active Disruption Case
        m = re.match(r"^/api/simulations/([^/]+)/promote$", path)
        if m and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            sim_id = m.group(1)
            row = conn.execute("SELECT * FROM simulations WHERE id = ?", (sim_id,)).fetchone()
            if not row:
                self._send_json({"error": "Simulation not found"}, 404)
                return
            if user["role"] == "company" and row["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            did = gen_id("DIS")
            now = utc_now()
            mats = [row["affected_material"]] if row["affected_material"] else ["Simulated Component"]
            conn.execute(
                """INSERT INTO disruptions (id, company_id, supplier_id, relationship_id, affected_materials, reason, severity, status, estimated_duration_days, selected_alternative_id, reported_by, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (did, row["company_id"], row["target_entity_id"], None, json.dumps(mats), f"[Promoted from {sim_id}] {row['title']}", "high", "open", 21, None, user["id"], now, now),
            )
            conn.execute("UPDATE simulations SET saved_as_disruption_id = ? WHERE id = ?", (did, sim_id))
            # Auto-create initial Recovery Command Center checklist tasks
            for idx, (ttitle, prio) in enumerate([
                ("Confirm affected inventory buffer & production runway", "critical"),
                ("Open Lifeline Recovery Passport for top backup candidate(s)", "high"),
                ("Verify technical specification & certification evidence", "high"),
                ("Obtain written available capacity confirmation from backup supplier", "high"),
                ("Review commercial terms & approve replacement allocation", "medium"),
            ], 1):
                conn.execute(
                    """INSERT INTO recovery_tasks (id, disruption_id, company_id, title, owner_name, owner_role, priority, status, notes, created_at, updated_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (gen_id("TSK"), did, row["company_id"], ttitle, user["full_name"], user["role"], prio, "todo", "", now, now),
                )
            log_audit(conn, user, "PROMOTE_SIMULATION", "disruption", did, f"Promoted simulation {sim_id} to active disruption case.")
            conn.commit()
            self._send_json({"ok": True, "disruption_id": did}, 201)
            return

        # Supplier Evidence Management
        m = re.match(r"^/api/suppliers/([^/]+)/evidence$", path)
        if m and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            sid = m.group(1)
            rows = [dict(r) for r in conn.execute("SELECT * FROM supplier_evidence WHERE supplier_id = ? ORDER BY created_at DESC", (sid,)).fetchall()]
            self._send_json({"evidence": rows})
            return

        if m and method == "POST":
            user = self._require_auth(conn, ["admin", "supplier"])
            if not user:
                return
            sid = m.group(1)
            if user["role"] == "supplier" and user["entity_id"] != sid:
                self._send_json({"error": "Forbidden: cannot add evidence to another supplier."}, 403)
                return
            body = self._read_json()
            claim_text = (body.get("claim_text") or "").strip()
            if not claim_text:
                self._send_json({"error": "claim_text is required"}, 400)
                return
            ev_id = gen_id("EVD")
            now = utc_now()
            vstat = "pending"  # Never auto-verify claims on submission!
            conn.execute(
                """INSERT INTO supplier_evidence (id, supplier_id, claim_type, claim_text, source, verification_status, verified_by, verified_at, expiry_date, notes, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    ev_id, sid, body.get("claim_type") or "technical_spec", claim_text,
                    body.get("source") or "Direct Submission", vstat, None, None,
                    body.get("expiry_date") or None, body.get("notes") or "", now,
                ),
            )
            log_audit(conn, user, "ADD_EVIDENCE", "supplier", sid, f"Added pending evidence claim ({ev_id}).")
            conn.commit()
            self._send_json({"ok": True, "id": ev_id, "verification_status": vstat}, 201)
            return

        m = re.match(r"^/api/evidence/([^/]+)$", path)
        if m and method in ("PUT", "PATCH"):
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            ev_id = m.group(1)
            body = self._read_json()
            status = body.get("verification_status", "verified")
            if status not in ("verified", "pending", "expired", "rejected"):
                self._send_json({"error": "Invalid verification_status"}, 400)
                return
            now = utc_now()
            cur = conn.execute(
                "UPDATE supplier_evidence SET verification_status=?, verified_by=?, verified_at=?, notes=COALESCE(?, notes) WHERE id=?",
                (status, user["full_name"] if status == "verified" else None, now if status == "verified" else None, body.get("notes"), ev_id),
            )
            if cur.rowcount == 0:
                self._send_json({"error": "Evidence record not found"}, 404)
                return
            log_audit(conn, user, "VERIFY_EVIDENCE", "evidence", ev_id, f"Set evidence verification status to {status.upper()}.")
            conn.commit()
            self._send_json({"ok": True, "id": ev_id, "verification_status": status})
            return

        # Lifeline Recovery Passport (Signature Feature!)
        if path == "/api/recovery-passports" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            companies, suppliers, _, _, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            if user["role"] == "company":
                rows = conn.execute("SELECT * FROM recovery_passports WHERE company_id = ? ORDER BY updated_at DESC", (user["entity_id"],)).fetchall()
            elif user["role"] == "supplier":
                rows = conn.execute("SELECT * FROM recovery_passports WHERE candidate_supplier_id = ? ORDER BY updated_at DESC", (user["entity_id"],)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM recovery_passports ORDER BY updated_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["approval_history"] = json.loads(d.get("approval_history") or "[]")
                d["company_name"] = comp_map.get(d["company_id"], {}).get("name", d["company_id"])
                d["candidate_supplier_name"] = sup_map.get(d["candidate_supplier_id"], {}).get("name", d["candidate_supplier_id"])
                d["failed_supplier_name"] = sup_map.get(d["failed_supplier_id"], {}).get("name", d["failed_supplier_id"]) if d.get("failed_supplier_id") else None
                out.append(d)
            self._send_json({"passports": out})
            return

        if path == "/api/recovery-passports" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            cid = user["entity_id"] if user["role"] == "company" else (body.get("company_id") or "COMP-001")
            cand_sid = body.get("candidate_supplier_id")
            mat = (body.get("material_name") or "").strip()
            if not cand_sid or not mat:
                self._send_json({"error": "candidate_supplier_id and material_name are required"}, 400)
                return
            pid = gen_id("LRP")
            now = utc_now()
            hist = [{"ts": now, "actor": user["full_name"], "action": "Created Lifeline Recovery Passport (status: candidate_found)"}]
            conn.execute(
                """INSERT INTO recovery_passports (
                    id, company_id, disruption_id, failed_supplier_id, candidate_supplier_id, material_name,
                    overall_status, rationale, unit, approval_history, reviewed_by, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    pid, cid, body.get("disruption_id") or None, body.get("failed_supplier_id") or None,
                    cand_sid, mat, "candidate_found", body.get("rationale") or "",
                    body.get("unit") or "units/mo", json.dumps(hist), user["full_name"], now, now,
                ),
            )
            log_audit(conn, user, "CREATE_PASSPORT", "recovery_passport", pid, f"Opened Lifeline Recovery Passport for {cand_sid} ({mat}).")
            conn.commit()
            self._send_json({"ok": True, "id": pid, "overall_status": "candidate_found"}, 201)
            return

        m = re.match(r"^/api/recovery-passports/([^/]+)$", path)
        if m and method in ("PUT", "PATCH"):
            user = self._require_auth(conn, ["admin", "company", "supplier"])
            if not user:
                return
            pid = m.group(1)
            row = conn.execute("SELECT * FROM recovery_passports WHERE id = ?", (pid,)).fetchone()
            if not row:
                self._send_json({"error": "Recovery Passport not found"}, 404)
                return
            if user["role"] == "company" and row["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            if user["role"] == "supplier" and row["candidate_supplier_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            body = self._read_json()
            existing = dict(row)
            hist = json.loads(existing.get("approval_history") or "[]")
            now = utc_now()
            allowed_fields = [
                "overall_status", "tech_spec_status", "quality_status", "certification_status",
                "production_capacity_status", "available_capacity_status", "lead_time_status",
                "moq_status", "commercial_status", "logistics_status", "buyer_approval_status",
                "commercial_terms", "rationale",
            ]
            # Suppliers can only update capacity/MOQ/lead-time self-declarations — never buyer_approval!
            if user["role"] == "supplier":
                allowed_fields = ["production_capacity_status", "available_capacity_status", "lead_time_status", "moq_status", "commercial_terms"]
            updates = {}
            for k in allowed_fields:
                if k in body and body[k] is not None:
                    updates[k] = body[k]
            if body.get("moq_value") not in (None, ""):
                updates["moq_value"] = float(body["moq_value"])
            if body.get("quoted_lead_time_days") not in (None, ""):
                updates["quoted_lead_time_days"] = int(body["quoted_lead_time_days"])
            if body.get("confirmed_capacity") not in (None, ""):
                updates["confirmed_capacity"] = float(body["confirmed_capacity"])
            updates["updated_at"] = now
            if user["role"] in ("admin", "company"):
                updates["reviewed_by"] = user["full_name"]
            if updates.get("overall_status") and updates["overall_status"] != existing["overall_status"]:
                hist.append({"ts": now, "actor": user["full_name"], "action": f"Status changed: {existing['overall_status']} -> {updates['overall_status']}"})
            else:
                hist.append({"ts": now, "actor": user["full_name"], "action": f"Updated fields: {', '.join(k for k in updates if k not in ('updated_at','reviewed_by'))}"})
            updates["approval_history"] = json.dumps(hist)
            sets = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(f"UPDATE recovery_passports SET {sets} WHERE id = ?", list(updates.values()) + [pid])
            log_audit(conn, user, "UPDATE_PASSPORT", "recovery_passport", pid, f"Updated Recovery Passport ({updates.get('overall_status', existing['overall_status'])}).")
            conn.commit()
            self._send_json({"ok": True, "id": pid, "overall_status": updates.get("overall_status", existing["overall_status"])})
            return

        # Capacity Exchange (controlled B2B published capacity)
        if path == "/api/capacity-exchange" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            _, suppliers, _, _, _ = self._load_all(conn)
            sup_map = {s["id"]: s for s in suppliers}
            if user["role"] == "supplier":
                rows = conn.execute("SELECT * FROM capacity_offers WHERE supplier_id = ? OR visibility = 'network' ORDER BY updated_at DESC", (user["entity_id"],)).fetchall()
            elif user["role"] == "company":
                rows = conn.execute("SELECT * FROM capacity_offers WHERE visibility = 'network' ORDER BY updated_at DESC").fetchall()
            else:
                rows = conn.execute("SELECT * FROM capacity_offers ORDER BY updated_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                s = sup_map.get(d["supplier_id"], {})
                d["supplier_name"] = s.get("name", d["supplier_id"])
                d["location"] = s.get("location", "")
                d["supplier_verification"] = s.get("verification_status", "pending")
                d["is_demo"] = bool(d["is_demo"])
                out.append(d)
            self._send_json({"offers": out})
            return

        if path == "/api/capacity-exchange" and method == "POST":
            user = self._require_auth(conn, ["admin", "supplier"])
            if not user:
                return
            body = self._read_json()
            sid = user["entity_id"] if user["role"] == "supplier" else body.get("supplier_id")
            comp_name = (body.get("component_name") or "").strip()
            if not sid or not comp_name:
                self._send_json({"error": "supplier_id and component_name are required"}, 400)
                return
            oid = gen_id("CAP")
            now = utc_now()
            # Unconfirmed self-published capacity is NEVER marked verified automatically
            vstat = "unverified"
            conn.execute(
                """INSERT INTO capacity_offers (id, supplier_id, component_name, stated_capacity, confirmed_available_capacity,
                   unit, moq, lead_time_days, verification_status, visibility, valid_until, notes, is_demo, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    oid, sid, comp_name,
                    float(body["stated_capacity"]) if body.get("stated_capacity") not in (None, "") else None,
                    None,
                    body.get("unit") or "units/mo",
                    float(body["moq"]) if body.get("moq") not in (None, "") else None,
                    int(body["lead_time_days"]) if body.get("lead_time_days") not in (None, "") else None,
                    vstat,
                    body.get("visibility") if body.get("visibility") in ("network", "private") else "network",
                    body.get("valid_until") or None,
                    body.get("notes") or "", 0, now, now,
                ),
            )
            log_audit(conn, user, "PUBLISH_CAPACITY", "capacity_offer", oid, f"Published unverified capacity offer for {comp_name}.")
            conn.commit()
            self._send_json({"ok": True, "id": oid, "verification_status": vstat}, 201)
            return

        m = re.match(r"^/api/capacity-exchange/([^/]+)$", path)
        if m and method == "DELETE":
            user = self._require_auth(conn, ["admin", "supplier"])
            if not user:
                return
            oid = m.group(1)
            row = conn.execute("SELECT supplier_id FROM capacity_offers WHERE id = ?", (oid,)).fetchone()
            if not row:
                self._send_json({"error": "Offer not found"}, 404)
                return
            if user["role"] == "supplier" and row["supplier_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            conn.execute("DELETE FROM capacity_offers WHERE id = ?", (oid,))
            log_audit(conn, user, "DELETE_CAPACITY", "capacity_offer", oid, "Removed capacity offer.")
            conn.commit()
            self._send_json({"ok": True})
            return

        # Recovery Command Center (Tasks & Strategies per disruption)
        m = re.match(r"^/api/disruptions/([^/]+)/command-center$", path)
        if m and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            did = m.group(1)
            dis = conn.execute("SELECT * FROM disruptions WHERE id = ?", (did,)).fetchone()
            if not dis:
                self._send_json({"error": "Disruption not found"}, 404)
                return
            if user["role"] == "company" and dis["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            tasks = [dict(r) for r in conn.execute("SELECT * FROM recovery_tasks WHERE disruption_id = ? ORDER BY created_at ASC", (did,)).fetchall()]
            strategies = [dict(r) for r in conn.execute("SELECT * FROM recovery_strategies WHERE disruption_id = ? ORDER BY created_at ASC", (did,)).fetchall()]
            if not strategies:
                # Seed default comparable strategies transparently (no fabricated costs!)
                now = utc_now()
                defaults = [
                    ("alternative_supplier", "Qualified Alternative Supplier", "Shift full affected demand to a verified backup supplier after Recovery Passport approval.", "Requires confirmed available capacity and technical fit.", "Lead time & MOQ qualification required.", None, "Requires supplier quote"),
                    ("split_sourcing", "Dual / Split Sourcing (60/40)", "Distribute volume across two compatible suppliers to eliminate single-source exposure.", "Both suppliers hold compatible specs and certifications.", "Higher coordination overhead & dual logistics.", None, "Requires dual quotes"),
                    ("inventory_allocation", "Buffer Inventory Reallocation", "Draw down existing safety stock while replacement orders are expedited.", "Actual on-hand buffer matches registry stock.", "Temporary bridge only; depletes safety stock.", 7, "Internal holding cost"),
                    ("production_reallocation", "Production Schedule Reallocation", "Resequence production lines toward unaffected SKUs during outage window.", "Customer order flexibility exists.", "May delay impacted customer deliveries.", 14, "Schedule variance"),
                    ("temporary_substitution", "Temporary Material Substitution", "Qualify an engineering-approved substitute grade while primary recovers.", "Engineering sign-off required before deployment.", "Strict quality & compliance gate.", 21, "Qualification & testing cost"),
                ]
                for stype, stitle, sdesc, sass, scons, sdays, scost in defaults:
                    sid_st = gen_id("STR")
                    conn.execute(
                        """INSERT INTO recovery_strategies (id, disruption_id, company_id, strategy_type, title, description, assumptions, constraints, estimated_time_days, estimated_cost_note, status, selected, created_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (sid_st, did, dis["company_id"], stype, stitle, sdesc, sass, scons, sdays, scost, "proposed", 0, now),
                    )
                conn.commit()
                strategies = [dict(r) for r in conn.execute("SELECT * FROM recovery_strategies WHERE disruption_id = ? ORDER BY created_at ASC", (did,)).fetchall()]
            passports = [dict(r) for r in conn.execute("SELECT * FROM recovery_passports WHERE disruption_id = ? OR (company_id = ? AND failed_supplier_id = ?)", (did, dis["company_id"], dis["supplier_id"])).fetchall()]
            enqs = [dict(r) for r in conn.execute("SELECT * FROM enquiries WHERE disruption_id = ? ORDER BY created_at DESC", (did,)).fetchall()]
            sup_row = conn.execute("SELECT name FROM suppliers WHERE id = ?", (dis["supplier_id"],)).fetchone()
            failed_sup_name = sup_row["name"] if sup_row else dis["supplier_id"]

            # Structured 9-stage operational recovery timeline derived strictly from database state
            has_pass = len(passports) > 0
            any_tech_ok = any(p.get("tech_spec_status") == "technical_fit_confirmed" for p in passports)
            any_cap_ok = any(p.get("available_capacity_status") == "capacity_confirmed" for p in passports)
            any_approved = any(p.get("buyer_approval_status") == "buyer_approved" for p in passports)
            any_enq = len(enqs) > 0
            any_accepted = any(e.get("status") in ("accepted", "quoted", "confirmed") for e in enqs)
            is_resolved = dis["status"] == "resolved"
            has_alt = bool(dis["selected_alternative_id"]) or any_approved

            def _stage(num, title, done, active, owner, ts, evidence, next_action):
                return {
                    "stage": num,
                    "title": title,
                    "status": "completed" if done else ("in_progress" if active else "pending"),
                    "owner": owner,
                    "timestamp": ts,
                    "evidence": evidence,
                    "next_action": next_action,
                    "comments": [t.get("notes") for t in tasks if int(t.get("stage_number") or 1) == num and t.get("notes")],
                }

            timeline = [
                _stage(1, "Disruption Detected", True, False, dis["reported_by"] or "System", dis["created_at"], f"Case {did} ({dis['severity'].upper()}) — {failed_sup_name}", "Review impact report"),
                _stage(2, "Affected Companies Identified", True, False, "Graph Engine", dis["updated_at"], f"Materials: {dis['affected_materials']}", "Run Blast-Radius check for downstream exposure"),
                _stage(3, "Alternative Suppliers Discovered", has_pass or any_enq or has_alt, not (has_pass or any_enq), "Matching Engine", passports[0]["created_at"] if has_pass else None, f"{len(passports)} Recovery Passport(s) opened" if has_pass else "Use Find Alternatives", "Open Recovery Passport for top candidate"),
                _stage(4, "Technical Qualification", any_tech_ok, has_pass and not any_tech_ok, "Engineering / Quality", passports[0]["updated_at"] if any_tech_ok else None, "tech_spec_status confirmed" if any_tech_ok else "Pending spec & cert review", "Confirm technical fit in Recovery Passport"),
                _stage(5, "Capacity Verification", any_cap_ok, any_tech_ok and not any_cap_ok, "Procurement", passports[0]["updated_at"] if any_cap_ok else None, "Confirmed available capacity recorded" if any_cap_ok else "Stated capacity unverified", "Verify committed vs. available capacity"),
                _stage(6, "Supplier Enquiry", any_enq, (any_cap_ok or has_pass) and not any_enq, "Procurement", enqs[0]["created_at"] if any_enq else None, f"{len(enqs)} enquiry(ies) sent" if any_enq else "No enquiry sent yet", "Send RFQ / supply enquiry to candidate"),
                _stage(7, "Supplier Acceptance", any_accepted, any_enq and not any_accepted, "Candidate Supplier", enqs[0]["updated_at"] if any_accepted else None, "Supplier responded / accepted" if any_accepted else "Awaiting supplier confirmation", "Track supplier quote & lead time"),
                _stage(8, "Recovery Allocation", has_alt, any_accepted and not has_alt, "Buyer Approver", dis["updated_at"] if has_alt else None, f"Allocated to {dis['selected_alternative_id']}" if dis["selected_alternative_id"] else ("Approved in Passport" if any_approved else "Pending buyer sign-off"), "Select backup supplier & finalize PO"),
                _stage(9, "Recovery Completion", is_resolved, has_alt and not is_resolved, "Recovery Owner", dis["updated_at"] if is_resolved else None, "Case marked RESOLVED" if is_resolved else "Monitoring ramp-up delivery", "Confirm delivery & close disruption case"),
            ]
            completed_stages = sum(1 for st in timeline if st["status"] == "completed")
            self._send_json({
                "disruption_id": did,
                "tasks": tasks,
                "strategies": strategies,
                "passports": passports,
                "enquiries": enqs,
                "timeline": timeline,
                "progress_pct": round(completed_stages / 9.0 * 100),
            })
            return

        m = re.match(r"^/api/disruptions/([^/]+)/tasks$", path)
        if m and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            did = m.group(1)
            dis = conn.execute("SELECT company_id FROM disruptions WHERE id = ?", (did,)).fetchone()
            if not dis:
                self._send_json({"error": "Disruption not found"}, 404)
                return
            if user["role"] == "company" and dis["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            body = self._read_json()
            title = (body.get("title") or "").strip()
            if not title:
                self._send_json({"error": "Task title is required"}, 400)
                return
            tid = gen_id("TSK")
            now = utc_now()
            conn.execute(
                """INSERT INTO recovery_tasks (id, disruption_id, company_id, title, owner_name, owner_role, priority, status, due_date, notes, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    tid, did, dis["company_id"], title,
                    body.get("owner_name") or user["full_name"], body.get("owner_role") or user["role"],
                    body.get("priority") or "medium", "todo", body.get("due_date") or None,
                    body.get("notes") or "", now, now,
                ),
            )
            log_audit(conn, user, "CREATE_TASK", "recovery_task", tid, f"Added recovery task '{title}' to {did}.")
            conn.commit()
            self._send_json({"ok": True, "id": tid}, 201)
            return

        m = re.match(r"^/api/tasks/([^/]+)$", path)
        if m and method in ("PUT", "PATCH"):
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            tid = m.group(1)
            row = conn.execute("SELECT * FROM recovery_tasks WHERE id = ?", (tid,)).fetchone()
            if not row:
                self._send_json({"error": "Task not found"}, 404)
                return
            if user["role"] == "company" and row["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            body = self._read_json()
            new_stat = body.get("status", row["status"])
            if new_stat not in ("todo", "in_progress", "blocked", "done"):
                self._send_json({"error": "Invalid task status"}, 400)
                return
            conn.execute("UPDATE recovery_tasks SET status=?, updated_at=? WHERE id=?", (new_stat, utc_now(), tid))
            log_audit(conn, user, "UPDATE_TASK", "recovery_task", tid, f"Task status -> {new_stat.upper()}.")
            conn.commit()
            self._send_json({"ok": True, "id": tid, "status": new_stat})
            return

        if m and method == "DELETE":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            tid = m.group(1)
            row = conn.execute("SELECT company_id FROM recovery_tasks WHERE id = ?", (tid,)).fetchone()
            if not row:
                self._send_json({"error": "Task not found"}, 404)
                return
            if user["role"] == "company" and row["company_id"] != user["entity_id"]:
                self._send_json({"error": "Forbidden"}, 403)
                return
            conn.execute("DELETE FROM recovery_tasks WHERE id = ?", (tid,))
            conn.commit()
            self._send_json({"ok": True})
            return

        # ---------------- AI ANALYST & CHATBOT ASSISTANT ----------------
        if path == "/api/ai/analyst" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            target_cid = user["entity_id"] if user["role"] == "company" else (self._q(qs, "company_id") or "COMP-001")
            comp = comp_map.get(target_cid) or (companies[0] if companies else None)
            if not comp:
                self._send_json({"error": "Company not found"}, 404)
                return
            report = build_ai_analyst_report(comp, companies, suppliers, relationships, disruptions)
            self._send_json(report)
            return

        if path == "/api/ai/chat" and method == "POST":
            user = self._require_auth(conn)
            if not user:
                return
            body = self._read_json()
            msg = str(body.get("message") or "").strip()
            companies, suppliers, relationships, disruptions, enquiries = self._load_all(conn)
            reply = answer_chatbot_message(msg, user, companies, suppliers, relationships, disruptions, enquiries)
            self._send_json(reply)
            return

        # ---------------- ANALYTICS: CRITICALITY & VULNERABILITY ----------------
        if path == "/api/analytics/criticality" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            ck = "crit_list:all"
            items = _cache_get(ck)
            if items is None:
                companies, suppliers, relationships, _, _ = self._load_all(conn)
                comp_map = {c["id"]: c for c in companies}
                items = [compute_supplier_criticality(s, relationships, suppliers, comp_map) for s in suppliers]
                items.sort(key=lambda x: -x["criticality_score"])
                _cache_set(ck, items)
            self._send_json({
                "methodology": (
                    "Composite criticality score (0-100): Dependent companies (25%), Single-source share (25%), "
                    "Alternative scarcity (20%), Material essentiality (20%), Switching difficulty (10%)."
                ),
                "suppliers": items,
            })
            return

        if path == "/api/analytics/vulnerability" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            cid = user["entity_id"] if user["role"] == "company" else self._q(qs, "company_id")
            ck = f"vuln_full:{cid or 'network'}"
            rep = _cache_get(ck)
            if rep is None:
                companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
                rep = compute_vulnerability_report(companies, suppliers, relationships, disruptions, company_id=cid)
                rep["separated_v2"] = compute_separated_vulnerability(companies, suppliers, relationships, disruptions, company_id=cid)
                _cache_set(ck, rep)
            self._send_json(rep)
            return

        if path == "/api/analytics/vulnerability-v2" and method in ("GET", "POST"):
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json() if method == "POST" else {}
            cid = user["entity_id"] if user["role"] == "company" else (body.get("company_id") or self._q(qs, "company_id"))
            custom_weights = body.get("weights") if isinstance(body.get("weights"), dict) else None
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            self._send_json(compute_separated_vulnerability(companies, suppliers, relationships, disruptions, custom_weights=custom_weights, company_id=cid))
            return

        # ---------------- GRAPH ANALYTICS (EXACT BRANDES, HARMONIC, BRIDGE) ----------------
        if path == "/api/analytics/graph-metrics" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            ck = f"graph_metrics:{user['role']}:{user.get('entity_id') or ''}"
            cached = _cache_get(ck)
            if cached is not None:
                self._send_json(cached)
                return
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            sub_tier_links = [dict(r) for r in conn.execute("SELECT * FROM sub_tier_links").fetchall()]
            if user["role"] == "company" and user.get("entity_id"):
                cid = user["entity_id"]
                relationships = [r for r in relationships if r["company_id"] == cid]
                linked_sups = {r["supplier_id"] for r in relationships}
                companies = [c for c in companies if c["id"] == cid]
                suppliers = [s for s in suppliers if s["id"] in linked_sups]
            elif user["role"] == "supplier" and user.get("entity_id"):
                sid = user["entity_id"]
                relationships = [r for r in relationships if r["supplier_id"] == sid]
                linked_comps = {r["company_id"] for r in relationships}
                suppliers = [s for s in suppliers if s["id"] == sid]
                companies = [c for c in companies if c["id"] in linked_comps]
            res = compute_graph_analytics(companies, suppliers, relationships, sub_tier_links)
            _cache_set(ck, res)
            self._send_json(res)
            return

        # ---------------- BLAST-RADIUS CASCADING SIMULATOR ----------------
        if path == "/api/blast-radius/simulate" and method == "POST":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            body = self._read_json()
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            sub_tier_links = [dict(r) for r in conn.execute("SELECT * FROM sub_tier_links").fetchall()]
            result = run_blast_radius_simulation(
                scenario_type=body.get("scenario_type") or "single_supplier",
                companies=companies,
                suppliers=suppliers,
                relationships=relationships,
                sub_tier_links=sub_tier_links,
                target_supplier_ids=body.get("target_supplier_ids") or ([body["target_supplier_id"]] if body.get("target_supplier_id") else []),
                geo_country=body.get("geo_country"),
                geo_lat=body.get("geo_lat"),
                geo_lon=body.get("geo_lon"),
                geo_radius_km=float(body.get("geo_radius_km") or 350.0),
                target_material=body.get("target_material"),
                lead_time_threshold_days=int(body.get("lead_time_threshold_days") or 18),
                severity_pct=float(body.get("severity_pct") or 100.0),
                delay_days=int(body.get("delay_days") or 21),
            )
            # RBAC: company users see only their own company inside affected_companies detail
            if user["role"] == "company" and user.get("entity_id"):
                result["affected_companies"] = [ac for ac in result["affected_companies"] if ac["company_id"] == user["entity_id"]]
                result["scoped_to_company_id"] = user["entity_id"]
            if body.get("save_run"):
                sim_id = gen_id("BLAST")
                now = utc_now()
                cid_store = user["entity_id"] if user["role"] == "company" else (body.get("company_id") or (companies[0]["id"] if companies else "COMP-001"))
                conn.execute(
                    """INSERT INTO simulations (id, company_id, title, scenario_type, target_entity_type, target_entity_id, affected_material, parameters_json, impact_json, assumptions_json, is_synthetic, created_by, created_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        sim_id, cid_store, f"Blast-Radius: {result['scenario_label']}",
                        result["scenario_type"], "blast_radius",
                        ",".join(result["parameters"]["target_supplier_ids"][:3]) or "network",
                        result["parameters"].get("target_material") or "",
                        json.dumps(result["parameters"]), json.dumps({"before_after": {
                            "disrupted_supply_fulfillment_pct": result["before_after"]["disrupted_fulfillment_pct"],
                            "potential_post_backup_fulfillment_pct": result["before_after"]["post_backup_fulfillment_pct"],
                        }, "state_counts": result["state_counts"]}),
                        json.dumps(result["evidence_separation"]["hypothetical"]),
                        1, user["full_name"], now,
                    ),
                )
                log_audit(conn, user, "BLAST_RADIUS_SIM", "simulation", sim_id, result["trigger_summary"])
                conn.commit()
                result["saved_simulation_id"] = sim_id
            result["available_scenarios"] = BLAST_SCENARIOS
            self._send_json(result)
            return

        # ---------------- DATA QUALITY & GOVERNANCE REPORT ----------------
        if path == "/api/governance/data-quality" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            ck = f"dq:{user['role']}:{user.get('entity_id') or ''}"
            cached = _cache_get(ck)
            if cached is not None:
                self._send_json(cached)
                return
            companies, suppliers, relationships, _, _ = self._load_all(conn)
            ev_rows = [dict(r) for r in conn.execute("SELECT * FROM supplier_evidence").fetchall()]
            sub_tier_links = [dict(r) for r in conn.execute("SELECT * FROM sub_tier_links").fetchall()]
            if user["role"] == "company" and user.get("entity_id"):
                cid = user["entity_id"]
                companies = [c for c in companies if c["id"] == cid]
                relationships = [r for r in relationships if r["company_id"] == cid]
                sids = {r["supplier_id"] for r in relationships}
                suppliers = [s for s in suppliers if s["id"] in sids]
                ev_rows = [e for e in ev_rows if e["supplier_id"] in sids]
            res = compute_data_quality_report(companies, suppliers, relationships, ev_rows, sub_tier_links)
            _cache_set(ck, res)
            self._send_json(res)
            return

        # ---------------- NETWORK GRAPH ----------------
        if path == "/api/graph" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            cid = user["entity_id"] if user["role"] == "company" else self._q(qs, "company_id")
            show_alts = parse_bool(self._q(qs, "show_alternatives", "true"))
            q_mat = (self._q(qs, "material") or "").strip().lower()
            q_geo = (self._q(qs, "geo") or "").strip().lower()
            q_risk = (self._q(qs, "risk") or "").strip().lower()
            gck = f"graph:{cid or 'all'}:{show_alts}:{q_mat}:{q_geo}:{q_risk}"
            cached_g = _cache_get(gck)
            if cached_g is not None:
                self._send_json(cached_g)
                return
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}

            nodes = []
            edges = []
            seen_nodes = set()

            scoped_companies = [c for c in companies if not cid or c["id"] == cid]
            for c in scoped_companies:
                nodes.append({
                    "id": c["id"], "label": c["name"], "short": c["company_code"],
                    "type": "company", "industry": c["industry"], "location": c["location"],
                    "status": c["verification_status"], "lat": c["latitude"], "lon": c["longitude"],
                })
                seen_nodes.add(c["id"])

            scoped_rels = [r for r in relationships if not cid or r["company_id"] == cid]
            for r in scoped_rels:
                s = sup_map.get(r["supplier_id"])
                if not s:
                    continue
                if s["id"] not in seen_nodes:
                    crit = compute_supplier_criticality(s, relationships, suppliers, comp_map)
                    nodes.append({
                        "id": s["id"], "label": s["name"], "short": s["supplier_code"],
                        "type": "supplier", "category": s["material_category"], "location": s["location"],
                        "status": s["operational_status"], "verification": s["verification_status"],
                        "criticality_score": crit["criticality_score"], "criticality_tier": crit["tier"],
                        "lat": s["latitude"], "lon": s["longitude"],
                    })
                    seen_nodes.add(s["id"])
                edges.append({
                    "id": r["id"], "source": r["company_id"], "target": r["supplier_id"],
                    "label": r["material_name"], "qty": f"{r['supply_quantity_monthly']:g} {r['unit']}",
                    "dependency_pct": r["dependency_pct"], "essentiality": r["essentiality"],
                    "status": "disrupted" if s["operational_status"] == "disrupted" else r["status"],
                    "kind": "primary" if r["dependency_pct"] >= 50 else "backup",
                    "provenance": "confirmed",
                    "relationship_kind": "supplies",
                })

            # Include confirmed & inferred sub-tier, route, and facility links for visible nodes
            for tl in conn.execute("SELECT * FROM sub_tier_links").fetchall():
                tld = dict(tl)
                if tld["target_id"] in seen_nodes:
                    if tld["source_id"] not in seen_nodes:
                        nodes.append({
                            "id": tld["source_id"], "label": tld["source_label"], "short": tld["source_type"].upper(),
                            "type": tld["source_type"], "location": "", "status": tld["provenance"],
                            "provenance": tld["provenance"], "confidence": tld["confidence"],
                        })
                        seen_nodes.add(tld["source_id"])
                    edges.append({
                        "id": tld["id"], "source": tld["source_id"], "target": tld["target_id"],
                        "label": f"{tld['relationship_kind']} ({tld['provenance']})",
                        "status": tld["provenance"], "kind": tld["provenance"],
                        "provenance": tld["provenance"], "relationship_kind": tld["relationship_kind"],
                    })

            # Recovery / Alternative edges for active disruptions or requested company
            active_dis = [d for d in disruptions if d["status"] != "resolved" and (not cid or d["company_id"] == cid)]
            if show_alts:
                for d in active_dis:
                    c = comp_map.get(d["company_id"])
                    if not c or not d["affected_materials"]:
                        continue
                    alts = find_alternative_suppliers(c, d["affected_materials"][0], 0, suppliers, exclude_supplier_ids={d["supplier_id"]})
                    for alt in [a for a in alts if a["supplier"]["operational_status"] == "active"][:3]:
                        asup = alt["supplier"]
                        if asup["id"] not in seen_nodes:
                            crit = compute_supplier_criticality(asup, relationships, suppliers, comp_map)
                            nodes.append({
                                "id": asup["id"], "label": asup["name"], "short": asup["supplier_code"],
                                "type": "supplier", "category": asup["material_category"], "location": asup["location"],
                                "status": asup["operational_status"], "verification": asup["verification_status"],
                                "criticality_score": crit["criticality_score"], "criticality_tier": crit["tier"],
                                "is_recovery_candidate": True, "lat": asup["latitude"], "lon": asup["longitude"],
                            })
                            seen_nodes.add(asup["id"])
                        edges.append({
                            "id": f"ALT-{d['id']}-{asup['id']}", "source": c["id"], "target": asup["id"],
                            "label": f"Alt ({alt['match_score']}%)", "qty": f"{alt['distance_km']} km",
                            "dependency_pct": 0, "essentiality": "recovery",
                            "status": "selected_recovery" if d.get("selected_alternative_id") == asup["id"] else "alternative",
                            "kind": "alternative", "match_score": alt["match_score"],
                        })

            sub_tier_links_all = [dict(tl) for tl in conn.execute("SELECT * FROM sub_tier_links").fetchall()]
            ga = compute_graph_analytics(
                scoped_companies,
                suppliers,
                scoped_rels,
                sub_tier_links_all,
            )
            nm_map = ga["node_metrics"]
            for nd in nodes:
                m_info = nm_map.get(nd["id"])
                if m_info:
                    nd["degree_centrality"] = m_info["degree_centrality"]
                    nd["betweenness_centrality"] = m_info["betweenness_centrality"]
                    nd["harmonic_closeness"] = m_info["harmonic_closeness"]
                    nd["weighted_downstream_reach"] = m_info["weighted_downstream_reach"]
                    nd["is_critical_bridge"] = m_info["is_critical_bridge"]
                    nd["centrality_explanation"] = m_info["explanation"]

            # Optional filters (material, country/geo, criticality risk tier)
            q_mat = (self._q(qs, "material") or "").strip().lower()
            q_geo = (self._q(qs, "geo") or "").strip().lower()
            q_risk = (self._q(qs, "risk") or "").strip().lower()
            if q_mat:
                edges = [e for e in edges if q_mat in (e.get("label", "").lower())]
                keep = {e["source"] for e in edges} | {e["target"] for e in edges}
                nodes = [n for n in nodes if n["id"] in keep]
            if q_geo:
                nodes = [n for n in nodes if q_geo in (n.get("location", "").lower())]
                keep = {n["id"] for n in nodes}
                edges = [e for e in edges if e["source"] in keep and e["target"] in keep]
            if q_risk in ("very_high", "high", "medium", "low"):
                keep_sup = {n["id"] for n in nodes if n["type"] != "supplier" or n.get("criticality_tier") == q_risk or n.get("is_recovery_candidate")}
                nodes = [n for n in nodes if n["id"] in keep_sup]
                edges = [e for e in edges if e["source"] in keep_sup and e["target"] in keep_sup]

            graph_payload = {
                "nodes": nodes,
                "edges": edges,
                "active_disruptions": active_dis,
                "analytics_summary": ga["summary"],
                "methodology": ga["methodology"],
            }
            _cache_set(gck, graph_payload)
            self._send_json(graph_payload)
            return

        # ---------------- MAP DATA ----------------
        if path == "/api/map-data" and method == "GET":
            user = self._require_auth(conn)
            if not user:
                return
            ck = "map_data:all"
            cached = _cache_get(ck)
            if cached is not None:
                self._send_json(cached)
                return
            companies, suppliers, relationships, disruptions, _ = self._load_all(conn)
            comp_map = {c["id"]: c for c in companies}
            sup_map = {s["id"]: s for s in suppliers}
            crit_list = _cache_get("crit_list:all")
            if crit_list is None:
                crit_list = sorted(
                    [compute_supplier_criticality(s, relationships, suppliers, comp_map) for s in suppliers],
                    key=lambda x: -x["criticality_score"],
                )
                _cache_set("crit_list:all", crit_list)
            crit_by_id = {c["supplier_id"]: c for c in crit_list}
            enriched_suppliers = []
            for s in suppliers:
                crit = crit_by_id[s["id"]]
                es = dict(s)
                es["criticality_score"] = crit["criticality_score"]
                es["criticality_tier"] = crit["tier"]
                es["criticality_level"] = crit["level"]
                es["dependent_companies_count"] = crit["dependent_companies_count"]
                enriched_suppliers.append(es)
            payload = {
                "companies": companies,
                "suppliers": enriched_suppliers,
                "relationships": relationships,
                "disruptions": [self._enrich_disruption(d, comp_map, sup_map, relationships, suppliers) for d in disruptions if d["status"] != "resolved"],
            }
            _cache_set(ck, payload)
            self._send_json(payload)
            return

        # ---------------- AUDIT LOGS & EXPORTS ----------------
        if path == "/api/audit-logs" and method == "GET":
            user = self._require_auth(conn, ["admin"])
            if not user:
                return
            limit = max(1, min(200, int(self._q(qs, "limit", "60"))))
            rows = [dict(r) for r in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
            self._send_json({"logs": rows})
            return

        if path == "/api/export/suppliers.csv" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            _, suppliers, _, _, _ = self._load_all(conn)
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["ID", "Code", "Name", "Category", "Industry", "Products", "Location", "Country", "Latitude", "Longitude", "Monthly Capacity", "Inventory", "Lead Time Days", "Certifications", "Status", "Verification", "Demo Sample"])
            for s in suppliers:
                writer.writerow([
                    s["id"], s["supplier_code"], s["name"], s["material_category"], s["industry"],
                    "; ".join(s["products"]), s["location"], s["country"], s["latitude"], s["longitude"],
                    s["monthly_supply_capacity"], s["available_inventory"], s["lead_time_days"],
                    "; ".join(s["certifications"]), s["operational_status"], s["verification_status"], s["is_demo"],
                ])
            self._send_text(buf.getvalue(), "text/csv; charset=utf-8", filename="lifeline_graph_suppliers.csv")
            return

        if path == "/api/export/companies.csv" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            companies, _, _, _, _ = self._load_all(conn)
            if user["role"] == "company":
                companies = [c for c in companies if c["id"] == user["entity_id"]]
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["ID", "Code", "Name", "Industry", "Location", "Country", "Latitude", "Longitude", "Required Materials", "Required Components", "Verification", "Demo Sample"])
            for c in companies:
                writer.writerow([
                    c["id"], c["company_code"], c["name"], c["industry"], c["location"], c["country"],
                    c["latitude"], c["longitude"], "; ".join(c["required_materials"]), "; ".join(c["required_components"]),
                    c["verification_status"], c["is_demo"],
                ])
            self._send_text(buf.getvalue(), "text/csv; charset=utf-8", filename="lifeline_graph_companies.csv")
            return

        if path == "/api/export/report.json" and method == "GET":
            user = self._require_auth(conn, ["admin", "company"])
            if not user:
                return
            companies, suppliers, relationships, disruptions, enquiries = self._load_all(conn)
            scoped_cid = user["entity_id"] if user["role"] == "company" else None
            comp_map = {c["id"]: c for c in companies}
            ev_rows = [dict(r) for r in conn.execute("SELECT * FROM supplier_evidence").fetchall()]
            sub_tier_rows = [dict(r) for r in conn.execute("SELECT * FROM sub_tier_links").fetchall()]
            report = {
                "generated_at": utc_now(),
                "platform": "LIFELINE GRAPH — Enterprise Supply Chain Resilience & Recovery Platform",
                "disclaimer": "Contains sample demonstration records clearly flagged with is_demo=true / data_classification='synthetic_demo'.",
                "vulnerability": compute_vulnerability_report(companies, suppliers, relationships, disruptions, company_id=scoped_cid),
                "separated_vulnerability_v2": compute_separated_vulnerability(companies, suppliers, relationships, disruptions, company_id=scoped_cid),
                "graph_analytics": compute_graph_analytics(companies, suppliers, relationships, sub_tier_rows)["summary"],
                "data_quality": compute_data_quality_report(companies, suppliers, relationships, ev_rows, sub_tier_rows),
                "supplier_criticality": sorted(
                    [compute_supplier_criticality(s, relationships, suppliers, comp_map) for s in suppliers],
                    key=lambda x: -x["criticality_score"],
                ),
                "counts": {"companies": len(companies), "suppliers": len(suppliers), "relationships": len(relationships), "disruptions": len(disruptions), "enquiries": len(enquiries)},
            }
            self._send_text(json.dumps(report, indent=2), "application/json; charset=utf-8", filename="lifeline_graph_resilience_report.json")
            return

        self._send_json({"error": f"Endpoint not found: {method} {path}"}, 404)

    def _build_disruption_report(self, dis, comp_map, sup_map, relationships, all_suppliers, all_disruptions):
        comp = comp_map[dis["company_id"]]
        sup = sup_map[dis["supplier_id"]]
        primary_mat = dis["affected_materials"][0] if dis["affected_materials"] else (sup["products"][0] if sup["products"] else "Unknown")
        rel = next((r for r in relationships if r["company_id"] == comp["id"] and r["supplier_id"] == sup["id"] and r["material_name"] == primary_mat), None)
        req_qty = float(rel["supply_quantity_monthly"]) if rel else float((comp["monthly_requirements"].get(primary_mat) or {}).get("qty") or 100.0)
        unit = rel["unit"] if rel else (comp["monthly_requirements"].get(primary_mat) or {}).get("unit", sup.get("capacity_unit", "tons/mo"))

        crit = compute_supplier_criticality(sup, relationships, all_suppliers, comp_map)
        vuln = compute_vulnerability_report(list(comp_map.values()), all_suppliers, relationships, all_disruptions, company_id=comp["id"])
        alts = find_alternative_suppliers(comp, primary_mat, req_qty, all_suppliers, exclude_supplier_ids={sup["id"]})

        active_alts = [a for a in alts if a["supplier"]["operational_status"] == "active"]
        top_alt = active_alts[0] if active_alts else (alts[0] if alts else None)
        if top_alt and top_alt["match_score"] >= 78:
            next_action = f"Send urgent replacement enquiry to {top_alt['name']} ({top_alt['distance_km']} km away, {top_alt['match_score']}% match score) to bridge {req_qty:g} {unit}."
        elif top_alt:
            next_action = f"Split volume across top {min(2, len(active_alts))} regional suppliers starting with {top_alt['name']} and verify technical specifications."
        else:
            next_action = "No fully active alternative found in registry. Initiate emergency RFP onboarding via Admin Portal."

        enriched_dis = self._enrich_disruption(dis, comp_map, sup_map, relationships, all_suppliers)
        other_affected = [
            {"company_id": r["company_id"], "company_name": comp_map[r["company_id"]]["name"], "material_name": r["material_name"], "dependency_pct": r["dependency_pct"]}
            for r in relationships if r["supplier_id"] == sup["id"] and r["company_id"] != comp["id"] and r["company_id"] in comp_map
        ]

        return {
            "disruption": enriched_dis,
            "failed_supplier": sup,
            "affected_company": comp,
            "affected_material": primary_mat,
            "affected_materials": dis["affected_materials"],
            "required_qty": req_qty,
            "unit": unit,
            "other_affected_companies": other_affected,
            "criticality": crit,
            "vulnerability": vuln,
            "alternatives": alts,
            "recommended_next_action": next_action,
            "recovery_steps": [
                {"step": 1, "label": "Disruption Reported", "done": True},
                {"step": 2, "label": "Impact & Criticality Analyzed", "done": True},
                {"step": 3, "label": "Alternatives Matched", "done": len(alts) > 0},
                {"step": 4, "label": "Enquiry Sent", "done": dis["status"] in ("enquiry_sent", "recovering", "resolved")},
                {"step": 5, "label": "Supplier Response / Recovery", "done": dis["status"] in ("recovering", "resolved")},
                {"step": 6, "label": "Supply Restored", "done": dis["status"] == "resolved"},
            ],
        }


def run_server():
    init_db()
    conn = get_conn()
    try:
        seed_expansion(conn)
        run_migrations(conn)
        _cleanup_stale_state(conn)
    finally:
        conn.close()
    server = LifelineHTTPServer((HOST, PORT), LifelineHandler)
    print(f"""
============================================================
  LIFELINE GRAPH v4.1 — High-Performance Resilience Server
  Listening on:      http://{HOST}:{PORT}
  Accept Queue:      {REQUEST_QUEUE_SIZE} | Max Concurrent: {MAX_CONCURRENT_REQUESTS}
  Socket Timeout:    {SOCKET_TIMEOUT_SECONDS}s | Cache TTL: {CACHE_TTL_SECONDS}s | Gzip: ON
  Passwordless Demo: {'ENABLED (ALLOW_DEMO_LOGIN=true)' if ALLOW_DEMO_LOGIN else 'DISABLED (Strict auth enforced)'}
  CORS Origin:       {ALLOWED_ORIGIN}
============================================================
""")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down LIFELINE GRAPH server.")
        server.server_close()


if __name__ == "__main__":
    run_server()
