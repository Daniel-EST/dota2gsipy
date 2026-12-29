"""Record what Dota 2 sends, one JSON object per line, for replay_payloads.py.

Usage: python record_payloads.py [FILE] [--no-minimap]

The recording is compressed, unless you give a file name that does not end in .zst.
The auth token is not saved, but names and Steam IDs are. Check the file before sharing it.
"""

import argparse
import json
from collections.abc import Mapping
from compression import zstd
from pathlib import Path
from typing import IO, Any

from dota2gsipy import GameState, GSIServer


def create(path: Path) -> IO[str]:
    # Mode "x" refuses to replace an existing recording.
    if path.suffix == ".zst":
        return zstd.open(path, "xt", encoding="utf-8")
    return path.open("x", encoding="utf-8")


def without_minimap(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Leave out the minimap, also from the sections that say what changed."""
    slim = {key: value for key, value in payload.items() if key != "minimap"}
    for key in ("previously", "added"):
        if isinstance(slim.get(key), dict):
            slim[key] = {name: value for name, value in slim[key].items() if name != "minimap"}
    return slim


def main() -> None:
    parser = argparse.ArgumentParser(description="Record what Dota 2 sends.")
    parser.add_argument("file", type=Path, nargs="?", default=Path("recording.jsonl.zst"))
    parser.add_argument(
        "--no-minimap", action="store_true", help="leave out the minimap, the largest section"
    )
    args = parser.parse_args()

    try:
        file = create(args.file)
    except FileExistsError:
        parser.error(f"{args.file} already exists. Delete it or choose another name")

    server = GSIServer(token="TOKENHERE")
    with file:

        @server.on_update
        def record(state: GameState) -> None:
            payload = without_minimap(state.raw) if args.no_minimap else state.raw
            file.write(json.dumps(payload, separators=(",", ":")) + "\n")
            # Keeps everything so far readable, even if the program is killed.
            file.flush()

        print(f"Recording to {args.file}. Press Ctrl+C to stop.")
        server.run()


if __name__ == "__main__":
    main()
