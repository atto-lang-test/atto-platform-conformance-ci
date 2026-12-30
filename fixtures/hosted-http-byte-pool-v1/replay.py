"""Independent real-socket oracle for the compiled actor byte client fixture."""
import concurrent.futures
import contextlib
import http.client
import http.server
import selectors
import signal
import subprocess
import sys
import tempfile
import threading
import time

PAYLOAD = bytes((0, 255, 128, 65, 10, 13, 1, 2, 3, 254))
lock = threading.Lock()
connections = 0
requests = []
active = set()
hold_next = threading.Event()
held = threading.Event()
release = threading.Event()


class Origin(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self):
        global connections
        super().setup()
        with lock:
            connections += 1
            self.identity = connections
            active.add(self.identity)

    def finish(self):
        try:
            super().finish()
        finally:
            with lock:
                active.discard(self.identity)

    def do_GET(self):
        with lock:
            requests.append((self.identity, self.path))
        if hold_next.is_set():
            hold_next.clear()
            held.set()
            release.wait(5)
        self.send_response(200)
        self.send_header("X-Repeat", "first")
        self.send_header("X-Repeat", "second")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            for part in (PAYLOAD[:2], PAYLOAD[2:7], PAYLOAD[7:]):
                self.wfile.write(f"{len(part):x}\r\n".encode() + part + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *_):
        pass


def request(port):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request("GET", "/")
        reply = connection.getresponse()
        return reply.status, reply.read()
    finally:
        connection.close()


@contextlib.contextmanager
def guest(command):
    with tempfile.TemporaryFile(mode="w+") as log:
        child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=log, text=True)
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(child.stdout, selectors.EVENT_READ)
                if not selector.select(20):
                    raise TimeoutError("compiled fixture did not publish a port")
            port = int(child.stdout.readline().strip())
            if not 1 <= port <= 65535:
                raise ValueError("invalid guest listen port")
            yield port
        finally:
            try:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait()
                        raise TimeoutError("guest did not physically retire")
                if child.returncode not in (0, 128 + signal.SIGTERM):
                    raise ValueError(f"guest exit status {child.returncode}")
            finally:
                child.stdout.close()
                log.seek(0)
                print(log.read())


def await_idle():
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        with lock:
            if not active:
                return
        time.sleep(.02)
    raise ValueError("upstream socket remained active after guest retirement")


def main(command):
    listen = "--allow-net-listen=127.0.0.1:0"
    connect = "--allow-net-connect=127.0.0.1:18083"
    if listen not in command or connect not in command:
        raise ValueError("explicit scoped listen and connect grants required")
    origin = http.server.ThreadingHTTPServer(("127.0.0.1", 18083), Origin)
    thread = threading.Thread(target=origin.serve_forever, daemon=True)
    thread.start()
    try:
        with guest(command) as port:
            assert request(port) == (200, PAYLOAD)
            assert request(port) == (200, PAYLOAD)
            with lock:
                assert len(requests) == 2 and requests[0][0] == requests[1][0]
                first_connection = requests[-1][0]

            # One physical origin connection is occupied while another
            # source actor requests checkout through the bounded pool.
            hold_next.set()
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as workers:
                first = workers.submit(request, port)
                assert held.wait(3), "first checkout never reached origin"
                second = workers.submit(request, port)
                try:
                    time.sleep(.1)
                    assert not second.done(), "second checkout settled before release"
                    with lock:
                        assert len(requests) == 3 and len(active) == 1
                finally:
                    release.set()
                assert first.result(timeout=6) == (200, PAYLOAD)
                assert second.result(timeout=6) == (200, PAYLOAD)
            with lock:
                assert len(requests) == 4 and all(x[0] == first_connection for x in requests)

            time.sleep(2.2)
            assert request(port) == (200, PAYLOAD)
            with lock:
                assert requests[-1][0] != first_connection
            print("HTTP_BYTE_POOL_SOURCE_PASS")
        await_idle()
        with lock:
            previous = connections, len(requests)
        with guest([arg for arg in command if arg != connect]) as port:
            assert request(port)[0] == 502
        with lock:
            assert (connections, len(requests)) == previous
        await_idle()
        print("HTTP_BYTE_POOL_PERMISSION_PRECONNECT_PASS")
    finally:
        release.set()
        origin.shutdown()
        origin.server_close()


if __name__ == "__main__":
    main(sys.argv[1:])
