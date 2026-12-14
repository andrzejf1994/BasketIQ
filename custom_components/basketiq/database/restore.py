"""Offline verified import. Supply destination JSON on stdin."""

import asyncio
import json
import sys
from pathlib import Path

from .store import Store


async def restore(snapshot: Path, config: dict):
    data = await asyncio.to_thread(
        lambda: json.loads(snapshot.read_text(encoding="utf-8"))
    )
    path = Path(config["path"]) if config["engine"] == "sqlite" else Path(".")
    target = await Store.open(config, path, seed=False)
    try:
        await target.restore(data)
    finally:
        await target.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(
            "Pass one export file and redirect a destination configuration to stdin"
        )
    try:
        asyncio.run(restore(Path(sys.argv[1]), json.load(sys.stdin)))
    except Exception as exc:
        raise SystemExit(f"Restore failed ({type(exc).__name__})") from None
