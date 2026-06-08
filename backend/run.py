"""Backend entry point that ensures SelectorEventLoop on Windows before uvicorn starts.

psycopg (used by AsyncPostgresSaver) is incompatible with ProactorEventLoop,
which is the Windows default in Python 3.8+. The policy must be set before
uvicorn calls asyncio.run(), which is why this wrapper exists.
"""
import sys

if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8123, reload=True)
