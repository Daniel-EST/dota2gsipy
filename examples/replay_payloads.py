"""Send recorded payloads to a running example, as if Dota 2 were open.

Usage: python replay_payloads.py FILE [--interval SECONDS] [--port PORT]
"""

import argparse
import json
import time
from collections.abc import Iterator
from compression import zstd
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen


def read(path: Path) -> Iterator[dict[str, Any]]:
    """Read a recording one update at a time, because they can be large."""
    file = (
        zstd.open(path, "rt", encoding="utf-8")
        if path.suffix == ".zst"
        else path.open(encoding="utf-8")
    )
    with file:
        try:
            for line in file:
                yield json.loads(line)
        except EOFError:
            print("The recording was interrupted, so it ends here")


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay Dota 2 payloads.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--interval", type=float, default=0.5)
    parser.add_argument("--port", type=int, default=4000)
    args = parser.parse_args()

    for payload in read(args.file):
        body = json.dumps(payload | {"auth": {"token": "TOKENHERE"}}).encode()
        request = Request(f"http://127.0.0.1:{args.port}/", data=body)
        with urlopen(request, timeout=5) as response:
            print(f"Sent an update: {response.status}")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
