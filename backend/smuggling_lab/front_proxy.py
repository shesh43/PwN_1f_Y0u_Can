"""
Naive front-end proxy for the request smuggling lab.

Simulates an edge proxy / WAF that blocks requests to /admin by looking
only at the request line of what it believes is ONE request. It frames
request bodies using Content-Length ONLY - it never looks at
Transfer-Encoding at all. Reuses a single persistent connection to the
backend for all forwarded traffic, exactly like a real reverse proxy's
connection pooling.

INTENTIONAL VULN (CWE-444 / HTTP Request Smuggling): because this proxy
frames on Content-Length while backend_stub.py frames on Transfer-Encoding
when both are present, an attacker can craft a request whose body (per
the proxy's framing) contains a second, hidden HTTP request. The proxy
sees it as body bytes and forwards it as-is. The backend parses it
differently, treats the hidden content as the START OF A NEW REQUEST,
and serves it - bypassing the proxy's /admin block entirely, because the
proxy's path check never saw that second request at all.
"""
import socket
import threading

LISTEN_HOST, LISTEN_PORT = "127.0.0.1", 9300
BACKEND_HOST, BACKEND_PORT = "127.0.0.1", 9400

BLOCKED_RESPONSE = (
    b"HTTP/1.1 403 Forbidden\r\nContent-Type: text/plain\r\nContent-Length: 20\r\n\r\n"
    b"Blocked by edge rule"
)

_backend_lock = threading.Lock()
_backend_conn = None


def get_backend_conn():
    global _backend_conn
    if _backend_conn is None:
        _backend_conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        _backend_conn.connect((BACKEND_HOST, BACKEND_PORT))
    return _backend_conn


def read_headers(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(1)
        if not chunk:
            return None
        data += chunk
    return data


def handle_client(client_conn):
    try:
        headers_raw = read_headers(client_conn)
        if not headers_raw:
            return
        lines = headers_raw.split(b"\r\n")
        request_line = lines[0].decode(errors="replace")
        path = request_line.split(" ")[1] if " " in request_line else "/"
        print(f"[front_proxy] saw request line: {request_line!r}  (path={path})")

        # The proxy's only security control: block /admin at this layer.
        if path == "/admin":
            print("[front_proxy] blocking /admin per edge rule")
            client_conn.sendall(BLOCKED_RESPONSE)
            return

        headers = {}
        for line in lines[1:]:
            if b":" in line:
                k, v = line.split(b":", 1)
                headers[k.strip().lower().decode()] = v.strip().decode()

        # VULN: frames the body using Content-Length ONLY. Never inspects
        # Transfer-Encoding at all, even when both headers are present.
        body = b""
        if "content-length" in headers:
            length = int(headers["content-length"])
            while len(body) < length:
                body += client_conn.recv(length - len(body))

        with _backend_lock:
            backend = get_backend_conn()
            forward = headers_raw + body
            print(f"[front_proxy] forwarding {len(forward)} bytes to backend")
            backend.sendall(forward)

            backend.settimeout(1.5)
            resp = b""
            try:
                while True:
                    chunk = backend.recv(4096)
                    if not chunk:
                        break
                    resp += chunk
            except socket.timeout:
                pass
            backend.settimeout(None)

        client_conn.sendall(resp)
    except Exception as e:
        print(f"[front_proxy] error: {e}")
    finally:
        client_conn.close()


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, LISTEN_PORT))
    srv.listen(5)
    print(f"[front_proxy] listening on {LISTEN_HOST}:{LISTEN_PORT}, forwarding to {BACKEND_HOST}:{BACKEND_PORT}")
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=handle_client, args=(conn,), daemon=True).start()


if __name__ == "__main__":
    main()
