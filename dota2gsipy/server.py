import hmac
import json
import logging
import os
from collections import deque
from collections.abc import Callable, Iterator
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Condition, Thread
from time import monotonic
from types import TracebackType
from typing import Any, Self

from .gamestate import GameState

logger = logging.getLogger(__name__)

type UpdateCallback = Callable[[GameState], object]

_MAX_BODY_BYTES = 10 * 1024 * 1024
_MAX_PENDING_STATES = 1000
# Waiting in short steps keeps Ctrl+C responsive on Windows, where an untimed wait ignores it.
_WAIT_STEP_SECONDS = 0.5


class GSIServer:
    """Listens for the updates that Dota 2 sends.

    Use :meth:`run` with :meth:`on_update` callbacks, or the server as a context manager
    with :meth:`states`.
    """

    def __init__(self, token: str, *, host: str = "127.0.0.1", port: int = 4000) -> None:
        self._token = token
        self._requested_address = (host, port)
        self._callbacks: list[UpdateCallback] = []
        self._changed = Condition()
        self._http_server: _HTTPServer | None = None
        self._latest: GameState | None = None
        self._received = 0
        self._queues: dict[int, deque[GameState]] = {}

    @property
    def address(self) -> tuple[str, int]:
        """The host and port in use. Port 0 is replaced by the real port once started."""
        server = self._http_server
        if server is None:
            return self._requested_address
        return self._requested_address[0], server.server_port

    @property
    def latest(self) -> GameState | None:
        """The last state received, or ``None`` before the first one."""
        return self._latest

    def on_update[F: UpdateCallback](self, callback: F) -> F:
        """Register a function that :meth:`run` calls with each state. Usable as a decorator."""
        self._callbacks.append(callback)
        return callback

    def start(self) -> None:
        """Start listening in the background and return immediately.

        Raises ``OSError`` if the address cannot be used, such as when the port is taken.
        """
        with self._changed:
            if self._http_server is not None:
                raise RuntimeError("The server is already running")
            server = _HTTPServer(self._requested_address, self._token, self._publish)
            self._latest = None
            self._http_server = server
        Thread(
            target=server.serve_forever, args=(0.1,), name="dota2gsipy-server", daemon=True
        ).start()
        logger.info("Listening for Dota 2 on http://%s:%d/", *self.address)

    def close(self) -> None:
        """Stop listening and end every :meth:`states` loop. Safe to call more than once."""
        with self._changed:
            server, self._http_server = self._http_server, None
            self._changed.notify_all()
        if server is not None:
            server.shutdown()
            server.server_close()
            logger.info("Server closed")

    def run(self) -> None:
        """Call the registered callbacks with each state, until Ctrl+C or :meth:`close`.

        Callbacks run on the calling thread. An exception in one is logged, and the server
        carries on.
        """
        try:
            if self._http_server is None:
                self.start()
            for state in self.states():
                for callback in self._callbacks:
                    try:
                        callback(state)
                    except Exception:
                        logger.exception("Error in update callback %r", callback)
        except KeyboardInterrupt:
            logger.info("Interrupted")
        finally:
            self.close()

    def states(self) -> Iterator[GameState]:
        """Iterate over states in order, waiting for new ones, until the server closes.

        Starts with the latest state if there is one. A loop that falls more than 1000 states
        behind loses the oldest ones.
        """
        queue: deque[GameState] = deque(maxlen=_MAX_PENDING_STATES)
        with self._changed:
            self._require_running()
            if self._latest is not None:
                queue.append(self._latest)
            self._queues[id(queue)] = queue
        return self._drain(queue)

    def wait_for_state(self, timeout: float | None = None) -> GameState:
        """Return the next state to arrive.

        Raises ``TimeoutError`` after ``timeout`` seconds, or ``RuntimeError`` if the server
        is not running or closes meanwhile.
        """
        with self._changed:
            self._require_running()
            seen = self._received
            self._wait_until(
                lambda: self._received != seen or self._http_server is None, timeout=timeout
            )
            if self._received == seen or self._latest is None:
                self._require_running()
                raise TimeoutError("No update from Dota 2 arrived in time")
            return self._latest

    def __enter__(self) -> Self:
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def _drain(self, queue: deque[GameState]) -> Iterator[GameState]:
        try:
            while True:
                with self._changed:
                    self._wait_until(lambda: bool(queue) or self._http_server is None)
                    if not queue:
                        return
                    state = queue.popleft()
                yield state
        finally:
            with self._changed:
                self._queues.pop(id(queue), None)

    def _wait_until(self, ready: Callable[[], bool], timeout: float | None = None) -> None:
        """Wait on the held condition until ``ready()`` or the timeout."""
        if timeout is not None:
            deadline = monotonic() + timeout
            while not ready() and (remaining := deadline - monotonic()) > 0:
                self._changed.wait(min(remaining, _WAIT_STEP_SECONDS))
            return
        while not ready():
            self._changed.wait(_WAIT_STEP_SECONDS)

    def _require_running(self) -> None:
        if self._http_server is None:
            raise RuntimeError("The server is not running")

    def _publish(self, state: GameState) -> None:
        with self._changed:
            self._latest = state
            self._received += 1
            for queue in self._queues.values():
                queue.append(state)
            self._changed.notify_all()


class _HTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows this option would let two programs listen on the same port.
    allow_reuse_address = os.name != "nt"
    allow_reuse_port = False

    def __init__(
        self, address: tuple[str, int], token: str, publish: Callable[[GameState], None]
    ) -> None:
        self.token = token.encode()
        self.publish = publish
        super().__init__(address, _RequestHandler)


class _RequestHandler(BaseHTTPRequestHandler):
    server: _HTTPServer
    timeout = 5  # Seconds before giving up on a stalled client.

    def do_POST(self) -> None:
        self._respond(self._receive())

    def _receive(self) -> HTTPStatus:
        length_header = self.headers.get("Content-Length")
        if length_header is None:
            return HTTPStatus.LENGTH_REQUIRED
        if not (length_header.isascii() and length_header.isdigit()):
            return HTTPStatus.BAD_REQUEST
        length = int(length_header) if len(length_header) < 20 else _MAX_BODY_BYTES + 1
        if length > _MAX_BODY_BYTES:
            return HTTPStatus.REQUEST_ENTITY_TOO_LARGE

        try:
            payload = json.loads(self.rfile.read(length))
        except ValueError, RecursionError:
            return HTTPStatus.BAD_REQUEST
        if not isinstance(payload, dict):
            return HTTPStatus.BAD_REQUEST

        if not self._is_authentic(payload):
            logger.warning("Refused an update: the auth token does not match")
            return HTTPStatus.UNAUTHORIZED
        self.server.publish(GameState.from_payload(payload))
        return HTTPStatus.OK

    def _is_authentic(self, payload: dict[str, Any]) -> bool:
        auth = payload.get("auth")
        token = auth.get("token") if isinstance(auth, dict) else None
        return isinstance(token, str) and hmac.compare_digest(
            token.encode(errors="replace"), self.server.token
        )

    def _respond(self, status: HTTPStatus) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        logger.debug("%s %s", self.address_string(), format % args)
