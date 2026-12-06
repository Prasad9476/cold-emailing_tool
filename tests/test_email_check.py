"""Unit tests with mocks (no network). Run: python tests/test_email_check.py"""
import importlib.util
import os
import smtplib
import socket
import unittest
from unittest import mock

p = os.path.join(os.path.dirname(__file__), "..", "email_check.py")
s = importlib.util.spec_from_file_location("ec", p)
ec = importlib.util.module_from_spec(s)
s.loader.exec_module(ec)


class FakeSMTP:
    code = 250
    quit_raises = False
    connect_raises = None

    def __init__(self, host, port, timeout=10):
        if FakeSMTP.connect_raises:
            raise FakeSMTP.connect_raises

    def ehlo_or_helo_if_needed(self):
        pass

    def mail(self, a):
        pass

    def rcpt(self, a):
        return FakeSMTP.code, b"x"

    def quit(self):
        if FakeSMTP.quit_raises:
            raise smtplib.SMTPServerDisconnected("closed")


class T(unittest.TestCase):
    def setUp(self):
        FakeSMTP.code, FakeSMTP.quit_raises, FakeSMTP.connect_raises = 250, False, None

    def run_probe(self):
        with mock.patch.object(ec.smtplib, "SMTP", FakeSMTP):
            return ec.probe_host("a.com", "mx.a.com")

    def test_catch_all(self):
        self.assertEqual(self.run_probe()[0], "catch-all")

    def test_rejected(self):
        FakeSMTP.code = 550
        self.assertEqual(self.run_probe()[0], "rejected")

    def test_inconclusive_4xx(self):
        FakeSMTP.code = 451
        self.assertEqual(self.run_probe()[0], "inconclusive")

    def test_quit_failure_does_not_mask_result(self):
        FakeSMTP.quit_raises = True
        self.assertEqual(self.run_probe()[0], "catch-all")

    def test_timeout_is_blocked(self):
        FakeSMTP.connect_raises = socket.timeout()
        self.assertEqual(self.run_probe()[0], "blocked")

    def test_no_mx(self):
        with mock.patch.object(ec, "get_mx", return_value=[]):
            self.assertEqual(ec.check_domain("a.com")["status"], "no-mx")

    def test_falls_back_to_second_mx(self):
        calls = []

        def fake(domain, host, timeout=10):
            calls.append(host)
            return ("blocked", "t") if host == "mx1" else ("rejected", "ok")

        with mock.patch.object(ec, "get_mx", return_value=["mx1", "mx2"]), mock.patch.object(ec, "probe_host", fake):
            r = ec.check_domain("a.com")
        self.assertEqual(r["status"], "rejected")
        self.assertIn("mx2", calls)


if __name__ == "__main__":
    unittest.main()
