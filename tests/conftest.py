import json
from collections.abc import Iterator
from http.client import HTTPConnection

import pytest

from dota2gsipy import GSIServer

TOKEN = "TOKENHERE"


def post(port: int, body: object, *, token: str = TOKEN) -> int:
    """POST bytes as they are, or a dict with the auth token added. Returns the status."""
    if isinstance(body, dict):
        body = {"auth": {"token": token}} | body
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("POST", "/", body=data)
        return connection.getresponse().status
    finally:
        connection.close()


@pytest.fixture
def server() -> Iterator[GSIServer]:
    with GSIServer(token=TOKEN, port=0) as running:
        yield running
