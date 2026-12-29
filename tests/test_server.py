import logging
import socket
import threading
import time
from collections.abc import Callable

import pytest
from conftest import TOKEN, post

from dota2gsipy import GameState, GSIServer


def gold(amount: int) -> dict[str, object]:
    return {"player": {"gold": amount}}


def later(action: Callable[[], object]) -> None:
    threading.Timer(0.2, action).start()


def test_start_returns_before_any_update(server: GSIServer) -> None:
    assert server.latest is None


def test_update_becomes_the_latest_state(server: GSIServer) -> None:
    assert post(server.address[1], gold(5)) == 200
    assert server.latest is not None
    assert server.latest.player.gold == 5


def test_response_starts_with_the_status_line(server: GSIServer) -> None:
    with socket.create_connection(server.address, timeout=5) as client:
        client.sendall(b"POST / HTTP/1.1\r\nContent-Length: 2\r\n\r\n{}")
        assert client.recv(1000).startswith(b"HTTP/1.0 401 ")


@pytest.mark.parametrize(
    ("body", "status"),
    [
        (b"{", 400),
        (b"\xff", 400),
        (b"[" * 200_000, 400),
        ([1], 400),
        ({"auth": None}, 401),
        ({"auth": {"token": 5}}, 401),
        ({"auth": {"token": "wrong"}}, 401),
        ({"auth": {"token": "\ud800"}}, 401),
    ],
)
def test_refuses_bad_requests(server: GSIServer, body: object, status: int) -> None:
    assert post(server.address[1], body) == status
    assert server.latest is None


@pytest.mark.parametrize(
    ("header", "status"),
    [
        (b"", b"411"),
        (b"Content-Length: -1\r\n", b"400"),
        (b"Content-Length: x\r\n", b"400"),
        (b"Content-Length: 99999999\r\n", b"413"),
        (b"Content-Length: " + b"9" * 5000 + b"\r\n", b"413"),
    ],
)
def test_refuses_bad_lengths(server: GSIServer, header: bytes, status: bytes) -> None:
    with socket.create_connection(server.address, timeout=5) as client:
        client.sendall(b"POST / HTTP/1.1\r\n" + header + b"\r\n")
        assert client.recv(1000).split()[1] == status


def test_stalled_client_does_not_block_others(server: GSIServer) -> None:
    with socket.create_connection(server.address) as stalled:
        stalled.sendall(b"POST / HTTP/1.1\r\nContent-Length: 50\r\n\r\n{")
        assert post(server.address[1], gold(5)) == 200


def test_prints_nothing(server: GSIServer, capfd: pytest.CaptureFixture[str]) -> None:
    post(server.address[1], gold(5))
    assert capfd.readouterr() == ("", "")


def test_states_yields_the_latest_then_every_update(server: GSIServer) -> None:
    post(server.address[1], gold(1))
    states = server.states()
    post(server.address[1], gold(2))
    post(server.address[1], gold(3))
    assert [next(states).player.gold for _ in range(3)] == [1, 2, 3]


def test_close_ends_states(server: GSIServer) -> None:
    later(server.close)
    assert list(server.states()) == []


def test_wait_for_state(server: GSIServer) -> None:
    post(server.address[1], gold(1))
    later(lambda: post(server.address[1], gold(2)))
    assert server.wait_for_state(timeout=5).player.gold == 2


def test_wait_for_state_times_out(server: GSIServer) -> None:
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        server.wait_for_state(timeout=0.1)
    assert time.monotonic() - started < 2


def test_wait_for_state_fails_when_closed(server: GSIServer) -> None:
    later(server.close)
    with pytest.raises(RuntimeError):
        server.wait_for_state()


def test_run_survives_a_failing_callback(caplog: pytest.LogCaptureFixture) -> None:
    server = GSIServer(token=TOKEN, port=0)
    seen: list[int | None] = []

    @server.on_update
    def fail(state: GameState) -> None:
        raise ValueError("broken callback")

    @server.on_update
    def record(state: GameState) -> None:
        seen.append(state.player.gold)
        if len(seen) == 2:
            server.close()

    server.start()
    port = server.address[1]
    later(lambda: [post(port, gold(1)), post(port, gold(2))])
    with caplog.at_level(logging.ERROR):
        server.run()
    assert seen == [1, 2]
    assert "broken callback" in caplog.text


def test_port_in_use_is_reported(server: GSIServer) -> None:
    with pytest.raises(OSError, match="in use"):
        GSIServer(token=TOKEN, port=server.address[1]).start()


def test_close_frees_the_port_and_allows_a_restart() -> None:
    server = GSIServer(token=TOKEN, port=0)
    server.start()
    port = server.address[1]
    server.close()
    server.close()
    with GSIServer(token=TOKEN, port=port):
        pass
    with server:
        assert server.latest is None


def test_needs_a_running_server() -> None:
    server = GSIServer(token=TOKEN)
    with pytest.raises(RuntimeError):
        server.states()
    with pytest.raises(RuntimeError):
        server.wait_for_state()
