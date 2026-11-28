"""
Naive backend server for the request smuggling lab.

Simulates an internal application server that trusts Transfer-Encoding
over Content-Length when both are present in a request - the "TE" side
of a classic CL.TE smuggling pair. Keeps the connection open between
requests (HTTP keep-alive), which is what allows a smuggled request to
be picked up as the start of the next message on the same socket.
"""
import socket

HOST, PORT = "127.0.0.1", 9400

SECRET_PAGE = (
    b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 64\r\n\r\n"
    b"ADMIN SECRET: internal metrics dashboard - reached via smuggling\n"
)
NORMAL_PAGE = (
    b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 15\r\n\r\n"
    b"OK from backend"
)


def read_headers(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(1)
        if not chunk:
            return None
        data += chunk
    return data


def read_chunked_body(conn):
    """Reads a chunked-encoded body until the terminating 0-size chunk."""
    body = b""
    while True:
        size_line = b""
        while not size_line.endswith(b"\r\n"):
            c = conn.recv(1)
            if not c:
                return body
            size_line += c
        size = int(size_line.strip(), 16)
        if size == 0:
            conn.recv(2)  # trailing CRLF after the 0-size chunk
            break
        chunk = b""
        while len(chunk) < size:
            chunk += conn.recv(size - len(chunk))
        body += chunk
        conn.recv(2)  # CRLF after each chunk's data
    return body


def read_fixed_body(conn, length):
    body = b""
    while len(body) < length:
        body += conn.recv(length - len(body))
    return body


def handle(conn):
    while True:
        headers_raw = read_headers(conn)
        if not headers_raw:
            return
        lines = headers_raw.split(b"\r\n")
        request_line = lines[0].decode(errors="replace")
        print(f"[backend] request line: {request_line!r}")
        headers = {}
        for line in lines[1:]:
            if b":" in line:
                k, v = line.split(b":", 1)
                headers[k.strip().lower().decode()] = v.strip().decode()

        # VULN: Transfer-Encoding is trusted FIRST if present, regardless
        # of a conflicting Content-Length also being present.
        if "transfer-encoding" in headers and "chunked" in headers["transfer-encoding"].lower():
            read_chunked_body(conn)
        elif "content-length" in headers:
            read_fixed_body(conn, int(headers["content-length"]))

        path = request_line.split(" ")[1] if " " in request_line else "/"
        resp = SECRET_PAGE if path == "/admin" else NORMAL_PAGE
        conn.sendall(resp)


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(5)
    print(f"[backend_stub] listening on {HOST}:{PORT}")
    while True:
        conn, _ = srv.accept()
        try:
            handle(conn)
        except Exception as e:
            print(f"[backend] error: {e}")
        finally:
            conn.close()


if __name__ == "__main__":
    main()
