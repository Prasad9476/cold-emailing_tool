#!/usr/bin/env python3
"""Minimal test-mode backend for Reachout.

SMTP credentials and the only permitted recipient are environment variables.
This server never accepts a founder address and never exposes credentials.
It uses only Python's standard library.
"""
import json
import os
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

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
    ATTEMPTS.write_text(json.dumps(rows[:500], indent=2), encoding="utf-8")

class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, body):
        raw = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", os.getenv("REACHOUT_ALLOWED_ORIGIN", "http://localhost:8000"))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", os.getenv("REACHOUT_ALLOWED_ORIGIN", "http://localhost:8000"))
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        if urlparse(self.path).path == "/api/email-config":
            c = config()
            self.send_json(200, {"testMode": True, "configured": bool(c["host"] and c["user"] and c["password"] and c["sender"] and c["recipient"]), "recipient": c["recipient"]})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/test-email":
            self.send_json(404, {"error": "Not found"})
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

if __name__ == "__main__":
    port = int(os.getenv("REACHOUT_PORT", "8000"))
    print(f"Reachout test backend listening on http://localhost:{port} (test mode only)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
