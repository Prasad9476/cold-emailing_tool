#!/usr/bin/env python3
"""
Domain check: MX lookup + catch-all probe (SMTP RCPT TO on a made-up address).
It does NOT send email and does NOT verify any founder's mailbox.

Usage:
  python email_check.py                     # prints report
  python email_check.py --out email_check_output.txt --json email_check_results.json
Standard library only. Windows, macOS and Linux.

Classification of the fake-address probe:
  catch-all      server answered 250 (accepts any address, so RCPT cannot verify a mailbox)
  rejected       server answered 550-554 (signal only; some servers also use 55x for policy/IP blocks)
  blocked        connection timed out or was refused on every MX host tried (port 25 likely blocked)
  inconclusive   any other reply code (e.g. 4xx greylisting)
"""
import argparse
import json
import smtplib
import socket
import subprocess
import time
from datetime import datetime

DOMAINS = [
    "razorpay.com",
    "meesho.com",
    "groww.in",
    "browserstack.com",
    "postman.com",
    "zeptonow.com",
    "zerodha.com",
    "sharechat.com",
    "nykaa.com",
    "druva.com",
    "freshworks.com",
    "udaan.com",
    "healthifyme.com",
    "olaelectric.com",
    "gupshup.io",
    "innovaccer.com",
    "chargebee.com",
    "unacademy.com",
    "cred.club",
    "zomato.com",
    "swiggy.com",
    "atherenergy.com",
    "phonepe.com",
    "sarvam.ai",
    "khatabook.com",
    "clear.in",
    "smallcase.com",
    "urbancompany.com",
    "sprinto.com",
    "zoho.com",
]

PROBE_LOCAL = "this-address-should-not-exist-12345"
MAX_MX = 3        # try up to 3 MX hosts per domain
RETRIES = 2       # attempts per MX host on timeout
PAUSE = 1.0       # seconds between domains (be polite)


def get_mx(domain):
    """MX hosts sorted by preference. Uses nslookup so it needs no extra packages."""
    try:
        out = subprocess.run(["nslookup", "-type=mx", domain], capture_output=True, text=True, timeout=15)
    except Exception:
        return []
    rows = []
    for line in (out.stdout + out.stderr).splitlines():
        low = line.lower()
        if "mail exchanger" in low:
            host = line.split("=")[-1].strip().rstrip(".")
            pref = 0
            if "preference" in low:
                try:
                    pref = int(low.split("preference")[1].split("=")[1].split(",")[0])
                except Exception:
                    pass
            if "." in host and host.lower() != domain.lower():
                rows.append((pref, host))
    seen, hosts = set(), []
    for _, h in sorted(rows):
        if h.lower() not in seen:
            seen.add(h.lower())
            hosts.append(h)
    return hosts


def probe_host(domain, mx_host, timeout=10):
    """One SMTP RCPT TO probe. Returns (status, detail)."""
    fake = "%s@%s" % (PROBE_LOCAL, domain)
    server = None
    try:
        server = smtplib.SMTP(mx_host, 25, timeout=timeout)
        server.ehlo_or_helo_if_needed()
        server.mail("test@example.com")
        code, _ = server.rcpt(fake)
    except (socket.timeout, TimeoutError):
        return "blocked", "timed out"
    except (ConnectionRefusedError, OSError) as e:
        return "blocked", str(e)[:80]
    except smtplib.SMTPException as e:
        return "inconclusive", "SMTP error: " + str(e)[:80]
    finally:
        if server is not None:
            try:
                server.quit()          # best effort; never overrides the RCPT result
            except Exception:
                pass
    if code == 250:
        return "catch-all", "accepted fake address (250)"
    if 550 <= code <= 554:
        return "rejected", "rejected fake address (%d)" % code
    return "inconclusive", "unexpected code %d" % code


def check_domain(domain):
    hosts = get_mx(domain)
    if not hosts:
        return {"domain": domain, "mx": False, "mx_hosts": [], "status": "no-mx", "detail": "no MX records found"}
    status, detail, used = "blocked", "no MX host reachable", None
    for host in hosts[:MAX_MX]:
        for _ in range(RETRIES):
            status, detail = probe_host(domain, host)
            used = host
            if status != "blocked":
                break
        if status != "blocked":
            break
    return {"domain": domain, "mx": True, "mx_hosts": hosts[:3], "probed": used, "status": status, "detail": detail}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="write the report to this UTF-8 file as well as printing it")
    ap.add_argument("--json", help="write machine-readable results to this file")
    args = ap.parse_args()

    started = datetime.now()   # one timestamp for both the report and the JSON
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    say("=" * 70)
    say("EMAIL DOMAIN CHECK REPORT  " + started.strftime("%Y-%m-%d %H:%M:%S"))
    say("Domains: %d. MX lookup + catch-all probe only. No mail is sent. No mailbox is verified." % len(DOMAINS))
    say("=" * 70)
    results = []
    for d in DOMAINS:
        r = check_domain(d)
        results.append(r)
        say("%-22s mx=%-5s %-12s %s" % (d, r["mx"], r["status"], r["detail"]))
        time.sleep(PAUSE)

    c = lambda s: sum(1 for r in results if r["status"] == s)
    say("")
    say("SUMMARY")
    say("Total domains: %d" % len(results))
    say("MX found: %d   No MX: %d" % (sum(1 for r in results if r["mx"]), c("no-mx")))
    say("Catch-all (accepted fake address): %d" % c("catch-all"))
    say("Rejected fake address: %d" % c("rejected"))
    say("Blocked / timed out on all tried MX hosts: %d" % c("blocked"))
    say("Inconclusive: %d" % c("inconclusive"))
    say("Interpretation: a rejection is a signal, not proof; catch-all domains cannot be verified this way.")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"run_at": started.isoformat(timespec="seconds"), "results": results}, f, indent=1)


if __name__ == "__main__":
    main()
