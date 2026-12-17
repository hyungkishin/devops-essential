#!/usr/bin/env python3
"""Verify distinct network failure boundaries without external connections."""

import http.client
from pathlib import Path
import shutil
import socket
import ssl
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from fixture import DemoHandler, dns_fixture, dns_question, http_fixture


class NetworkLabTest(unittest.TestCase):
    def test_http_success_returns_body(self):
        with http_fixture() as server:
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=1)
            try:
                connection.request("GET", "/ok")
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b"hello network lab\n")
            finally:
                connection.close()

    def test_http_failure_still_has_a_response(self):
        with http_fixture() as server:
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=1)
            try:
                connection.request("GET", "/unavailable")
                response = connection.getresponse()
                self.assertEqual(response.status, 503)
                self.assertEqual(response.read(), b"service unavailable\n")
            finally:
                connection.close()

    def test_response_timeout_after_connection_succeeds(self):
        with http_fixture() as server:
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=0.1)
            try:
                connection.connect()
                self.assertIsNotNone(connection.sock)
                connection.request("GET", "/slow")
                with self.assertRaises(socket.timeout):
                    connection.getresponse()
            finally:
                server.response_release.set()
                connection.close()

    def test_closed_port_refuses_connection(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reserved:
            reserved.bind(("127.0.0.1", 0))
            address = reserved.getsockname()
        with self.assertRaises(ConnectionRefusedError):
            with socket.create_connection(address, timeout=1):
                self.fail("Another process reused the closed fixture port")

    def test_dns_nxdomain_is_a_reply_not_a_timeout(self):
        with dns_fixture() as address:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
                client.settimeout(1)
                client.sendto(dns_question(), address)
                response, sender = client.recvfrom(512)
        transaction_id, flags, questions, answers, _, _ = struct.unpack("!6H", response[:12])
        self.assertEqual(sender, address)
        self.assertEqual(transaction_id, 1234)
        self.assertTrue(flags & 0x8000)
        self.assertEqual(flags & 0xF, 3)
        self.assertEqual((questions, answers), (1, 0))


@unittest.skipUnless(shutil.which("openssl"), "TLS checks require openssl")
class TlsLabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix="network-lab-")
        cls.certificate = Path(cls.directory.name) / "certificate.pem"
        private_key = Path(cls.directory.name) / "private-key.pem"
        configuration = Path(cls.directory.name) / "openssl.cnf"
        configuration.write_text(
            "[req]\nprompt=no\ndistinguished_name=dn\nx509_extensions=extensions\n"
            "[dn]\nCN=localhost\n[extensions]\nsubjectAltName=DNS:localhost\n"
            "basicConstraints=critical,CA:TRUE\nkeyUsage=critical,digitalSignature,keyCertSign\n",
            encoding="utf-8",
        )
        try:
            subprocess.run(
                ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                 "-keyout", str(private_key), "-out", str(cls.certificate), "-config", str(configuration)],
                check=True, capture_output=True, timeout=20,
            )
            private_key.chmod(0o600)
            cls.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            cls.context.load_cert_chain(cls.certificate, private_key)
        except Exception:
            cls.directory.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_trusted_certificate_and_matching_hostname_succeed(self):
        self.assert_successful_tls_http_request()

    def test_fragmented_tls_status_line_and_body_are_parsed(self):
        def serve_fragments(handler):
            body = b"hello network lab\n"
            fragments = [
                b"HTTP/1.0 2",
                b"00 OK\r\nContent-Length: " + str(len(body)).encode("ascii") + b"\r\n\r\n",
                b"hello ",
                b"network lab\n",
            ]
            for fragment in fragments:
                handler.wfile.write(fragment)

        with patch.object(DemoHandler, "do_GET", serve_fragments):
            self.assert_successful_tls_http_request()

    def assert_successful_tls_http_request(self):
        context = ssl.create_default_context(cafile=str(self.certificate))
        with http_fixture(self.context) as server:
            with socket.create_connection(("127.0.0.1", server.server_port), timeout=1) as raw:
                with context.wrap_socket(raw, server_hostname="localhost") as secured:
                    secured.sendall(b"GET /ok HTTP/1.0\r\nHost: localhost\r\n\r\n")
                    with http.client.HTTPResponse(secured) as response:
                        response.begin()
                        self.assertEqual(response.status, 200)
                        self.assertEqual(response.read(), b"hello network lab\n")

    def test_trusted_certificate_with_wrong_hostname_fails(self):
        context = ssl.create_default_context(cafile=str(self.certificate))
        with http_fixture(self.context) as server:
            with socket.create_connection(("127.0.0.1", server.server_port), timeout=1) as raw:
                with self.assertRaises(ssl.SSLCertVerificationError) as error:
                    with context.wrap_socket(raw, server_hostname="wrong.invalid"):
                        self.fail("Wrong hostname was accepted")
                self.assertIn("mismatch", error.exception.verify_message.lower())

    def test_untrusted_certificate_fails(self):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with http_fixture(self.context) as server:
            with socket.create_connection(("127.0.0.1", server.server_port), timeout=1) as raw:
                with self.assertRaises(ssl.SSLCertVerificationError):
                    with context.wrap_socket(raw, server_hostname="localhost"):
                        self.fail("Untrusted certificate was accepted")


if __name__ == "__main__":
    unittest.main(verbosity=2)
