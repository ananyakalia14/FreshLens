"""Exercise the actual ASGI app from browser tests without localhost networking."""

import asyncio
import base64
import json
import sys

import httpx

from services.app import app
from services.storage import initialize
from tests.inprocess import loop_factory


async def request(message):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), timeout=15) as client:
        response = await client.request(
            message["method"], message["url"], headers=message["headers"],
            content=base64.b64decode(message["body"]),
        )
    return {"status": response.status_code, "headers": dict(response.headers),
            "body": base64.b64encode(response.content).decode("ascii")}


def main():
    initialize()
    with asyncio.Runner(loop_factory=loop_factory) as runner:
        for line in sys.stdin:
            try:
                print(json.dumps(runner.run(request(json.loads(line)))), flush=True)
            except Exception as exc:
                print(json.dumps({"error": str(exc)}), flush=True)


if __name__ == "__main__":
    main()
