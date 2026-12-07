#!/usr/bin/env python3
"""Minimal test-mode backend for Reachout.

SMTP credentials and the only permitted recipient are environment variables.
This server never accepts a founder address and never exposes credentials.
It uses only Python's standard library.
"""
import json
import base64
import binascii
import os
import smtplib
import ssl
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from resume_extract import ExtractError, MAX_BYTES, extract_text
from resume_parser import parse_resume

ROOT = Path(__file__).resolve().parent
ATTEMPTS = ROOT / "test_email_attempts.json"

def config():
    return {
        "host": os.getenv("REACHOUT_SMTP_HOST", ""),
        "port": int(os.getenv("REACHOUT_SMTP_PORT", "587")),
        "user": os.getenv("REACHOUT_SMTP_USER", ""),
        "password": os.getenv("REACHOUT_SMTP_PASSWORD", ""),
        "sender": os.getenv("REACHOUT_SMTP_FROM", ""),
        "recipient": os.getenv("REACHOUT_TEST_RECIPIENT", ""),
    }

def record(payload):
    rows = []
    try:
        rows = json.loads(ATTEMPTS.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        pass
    rows.insert(0, payload)
    try:
        ATTEMPTS.write_text(json.dumps(rows[:500], indent=2), encoding="utf-8")
    except OSError:
        # Vercel functions have an ephemeral/read-only filesystem. Sending
        # the test email must not fail just because audit persistence is not
        # available there.
        pass

class Handler(BaseHTTPRequestHandler):
    _hits = {}

    def _cors_origin(self):
        configured = os.getenv("REACHOUT_ALLOWED_ORIGIN", "").strip()
        if configured:
            return configured
        origin = (self.headers.get("Origin") or "").strip()
        if origin.startswith("http://localhost:") or origin.startswith("http://127.0.0.1:"):
            return origin
        return "http://localhost:8000"

    def _rate_limited(self, bucket, limit, window):
        now = time.time()
        key = (self.client_address[0], bucket)
        hits = [t for t in self._hits.get(key, []) if now - t < window]
        if len(hits) >= limit:
            self._hits[key] = hits
            return True
        hits.append(now)
        self._hits[key] = hits
        return False

    def send_json(self, code, body):
        raw = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", self._cors_origin())
        self.send_header("Vary", "Origin")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self._cors_origin())
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path.replace("//", "/")
        if path.endswith(".py"): path = path[:-3]
        if path in ("/api/email-config", "/api/email_config"):
            c = config()
            self.send_json(200, {"testMode": True, "configured": bool(c["host"] and c["user"] and c["password"] and c["sender"] and c["recipient"]), "recipient": c["recipient"]})
        elif path == "/":
            self.send_json(200, {"ok": True, "service": "reachout-backend", "endpoints": ["/api/email-config", "POST /api/parse-resume", "POST /api/test-email"]})
        else:
            self.send_json(404, {"error": "Not found", "path": path})

    def do_POST(self):
        path = urlparse(self.path).path.replace("//", "/")
        if path.endswith(".py"): path = path[:-3]
        if path in ("/api/parse-resume", "/api/parse_resume"):
            if self._rate_limited("parse", limit=30, window=60):
                self.send_json(429, {"ok": False, "error": "Too many requests. Please wait a minute and try again."})
                return
            self.parse_resume_request()
            return
        if path not in ("/api/test-email", "/api/test_email"):
            self.send_json(404, {"error": "Not found"})
            return
        if self._rate_limited("email", limit=5, window=60):
            self.send_json(429, {"ok": False, "status": "Failed", "error": "Too many test-send attempts. Please wait a minute."})
            return
        try:
            size = min(int(self.headers.get("Content-Length", "0")), 100000)
            data = json.loads(self.rfile.read(size))
            recipient = str(data.get("to", "")).strip()
            c = config()
            if not c["host"] or not c["user"] or not c["password"] or not c["sender"] or not c["recipient"]:
                raise ValueError("SMTP is not configured. Set REACHOUT_SMTP_HOST, REACHOUT_SMTP_PORT, REACHOUT_SMTP_USER, REACHOUT_SMTP_PASSWORD, REACHOUT_SMTP_FROM, and REACHOUT_TEST_RECIPIENT.")
            if recipient.lower() != c["recipient"].lower():
                raise ValueError("Safety lock: test mail may only go to the configured authenticated user's test recipient.")
            if "@" not in recipient or "\n" in recipient or "\r" in recipient:
                raise ValueError("Invalid test recipient.")
            msg = EmailMessage()
            msg["From"], msg["To"], msg["Subject"] = c["sender"], recipient, str(data.get("subject", "Test email"))[:200]
            msg.set_content(str(data.get("body", ""))[:50000])
            with smtplib.SMTP(c["host"], c["port"], timeout=20) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(c["user"], c["password"])
                smtp.send_message(msg)
            record({"at": datetime.now(timezone.utc).isoformat(), "status": "Test Sent", "to": recipient, "founder": data.get("founder"), "startup": data.get("startup")})
            self.send_json(200, {"ok": True, "status": "Test Sent"})
        except (ValueError, smtplib.SMTPException, OSError, json.JSONDecodeError) as exc:
            record({"at": datetime.now(timezone.utc).isoformat(), "status": "Failed", "error": str(exc)[:300], "founder": data.get("founder") if "data" in locals() and isinstance(data, dict) else None, "startup": data.get("startup") if "data" in locals() and isinstance(data, dict) else None})
            self.send_json(400, {"ok": False, "status": "Failed", "error": str(exc)[:300]})

    def log_message(self, *_):
        pass

    def parse_resume_request(self):
        """Decode a bounded base64 upload and return text plus structured fields."""
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > MAX_BYTES * 2:
                raise ValueError("Resume upload is empty or larger than 8 MB.")
            data = json.loads(self.rfile.read(size))
            filename = str(data.get("filename", ""))[:255]
            mime = str(data.get("mime", "")).lower().strip()
            ext = os.path.splitext(filename)[1].lower()
            allowed = {
                ".pdf": {"application/pdf"},
                ".docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
                ".txt": {"text/plain", "text/markdown"},
            }
            if ext not in allowed:
                raise ExtractError("Unsupported file type. Upload a PDF, DOCX or TXT resume.")
            if mime and mime not in allowed[ext] and mime != "application/octet-stream":
                raise ExtractError("The file extension and MIME type do not match.")
            try:
                raw = base64.b64decode(str(data.get("content", "")), validate=True)
            except (ValueError, binascii.Error) as exc:
                raise ExtractError("The uploaded file could not be decoded.") from exc
            result = extract_text(raw, filename)
            result["profile"] = parse_resume(result["text"])
            self.send_json(200, result)
        except (ExtractError, ValueError, json.JSONDecodeError) as exc:
            self.send_json(400, {"ok": False, "error": str(exc)})

if __name__ == "__main__":
    port = int(os.getenv("REACHOUT_PORT", "8000"))
    print(f"Reachout test backend listening on http://localhost:{port} (test mode only)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
