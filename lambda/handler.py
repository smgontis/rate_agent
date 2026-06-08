"""Lambda entrypoint — mounts FastMCP http_app at /mcp, wrapped by Mangum.

path="/mcp" tells Mangum the ASGI app's own mount path, preventing the
307-redirect corruption seen when no path is supplied. stateless_http is
set on the FastMCP constructor in server.py so each invocation is sessionless.
A fresh http_app() is created per invocation to avoid the
StreamableHTTPSessionManager single-use constraint on warm containers.
"""

from mangum import Mangum
from server import mcp


def lambda_handler(event, context):
    app = mcp.http_app(path="/mcp")
    handler = Mangum(app, lifespan="on")
    return handler(event, context)
