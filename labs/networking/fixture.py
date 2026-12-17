#!/usr/bin/env python3
"""Loopback-only HTTP and DNS fixtures for network diagnosis exercises."""

import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socket
import struct
import threading


class DemoHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/slow":
            self.server.response_release.wait(timeout=3)
        status = 503 if self.path == "/unavailable" else 200
        body = b"service unavailable\n" if status == 503 else b"hello network lab\n"
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # A timeout exercise intentionally disconnects before the response.
            return

    def log_message(self, format_string, *args):
        return


@contextmanager
def http_fixture(tls_context=None):
    server = ThreadingHTTPServer(("127.0.0.1", 0), DemoHandler)
    server.response_release = threading.Event()
    if tls_context is not None:
        server.socket = tls_context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()
    try:
        yield server
    finally:
        server.response_release.set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        if thread.is_alive():
            raise RuntimeError("HTTP fixture did not stop")


def dns_question(name="missing.lab.invalid", transaction_id=1234):
    labels = name.rstrip(".").split(".")
    question = b"".join(bytes([len(label)]) + label.encode("ascii") for label in labels)
    header = struct.pack("!6H", transaction_id, 0x0100, 1, 0, 0, 0)
    return header + question + b"\x00" + struct.pack("!2H", 1, 1)


@contextmanager
def dns_fixture():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(("127.0.0.1", 0))
    server.settimeout(0.1)
    stopped = threading.Event()

    def serve():
        while not stopped.is_set():
            try:
                request, address = server.recvfrom(512)
            except socket.timeout:
                continue
            if len(request) < 12:
                continue
            transaction_id = struct.unpack("!H", request[:2])[0]
            # The fixture returns NXDOMAIN for its single-question A query.
            header = struct.pack("!6H", transaction_id, 0x8183, 1, 0, 0, 0)
            server.sendto(header + request[12:], address)

    thread = threading.Thread(target=serve)
    thread.start()
    try:
        yield server.getsockname()
    finally:
        stopped.set()
        thread.join(timeout=2)
        server.close()
        if thread.is_alive():
            raise RuntimeError("DNS fixture did not stop")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=120, help="Lifetime, 1 to 600 seconds")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600:
        parser.error("--seconds must be between 1 and 600")
    with http_fixture() as http_server, dns_fixture() as dns_address:
        print(f"HTTP http://127.0.0.1:{http_server.server_port}", flush=True)
        print(f"DNS 127.0.0.1 port {dns_address[1]}", flush=True)
        print("Paths: /ok, /unavailable, /slow. Stop with Ctrl-C.", flush=True)
        try:
            threading.Event().wait(args.seconds)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
