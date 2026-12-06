"""Serve the organization page and relay Qbitcoin P2P from the Cloudflare edge."""
import asyncio
import hashlib
import re
from functools import lru_cache

from aiohttp import web
from transport import DOMAIN, NETWORKS, PROTOCOL, ROOT, cloudflare_address, relay

MAX_PEERS = 72
active = set()


@lru_cache(maxsize=1)
def landing_html():
    def version(match):
        attr, url = match.groups()
        digest = hashlib.sha256((ROOT / "public" / url.lstrip("/")).read_bytes()).hexdigest()[:12]
        return f'{attr}="{url}?v={digest}"'
    return re.sub(r'(href|src)="(/(?:assets/[^"?]+|(?:theme|landing)\.css))"',
                  version, (ROOT / "index.html").read_text())


async def landing(request):
    return web.Response(text=landing_html(), content_type="text/html", headers={
        "Cache-Control": "no-store",
        "Content-Security-Policy": (
            "default-src 'none'; style-src 'self'; font-src 'self'; img-src 'self'; "
            "script-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        ),
        "X-Content-Type-Options": "nosniff",
    })


async def stylesheet(request):
    return web.FileResponse(ROOT / "public" / (request.match_info["name"] + ".css"))


async def download_peer(request):
    return web.FileResponse(ROOT / "qbit-peer.zip", headers={
        "Content-Type": "application/zip",
        "Cache-Control": "no-store",
        "Content-Disposition": 'attachment; filename="qbit-peer.zip"',
        "X-Content-Type-Options": "nosniff",
    })


async def health(request):
    return web.Response(text="ok\n")


async def peer(request):
    net = request.match_info["network"]
    if net not in NETWORKS:
        raise web.HTTPNotFound()
    edge = request.headers.getall("X-Qbit-Edge", [])
    if (request.headers.getall("Host", []) != [DOMAIN] or len(edge) != 1
            or not cloudflare_address(edge[0]) or request.headers.getall("X-Forwarded-Proto", []) != ["https"]):
        raise web.HTTPForbidden(text="Cloudflare edge with origin HTTPS required.\n")
    if (request.headers.getall("Sec-WebSocket-Protocol", []) != [PROTOCOL]
            or "Origin" in request.headers or request.method != "GET"):
        raise web.HTTPBadRequest(text="Use the Qbitcoin peer bridge.\n")
    ws = web.WebSocketResponse(protocols=[PROTOCOL], compress=False, max_msg_size=262144, heartbeat=30)
    if not ws.can_prepare(request).ok:
        raise web.HTTPBadRequest(text="WebSocket upgrade required.\n")
    if len(active) >= MAX_PEERS:
        raise web.HTTPServiceUnavailable(text="Peer limit reached.\n")
    active.add(ws)
    try:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection("srv-captain--qbit-core-" + net, NETWORKS[net]), timeout=8)
        except (OSError, asyncio.TimeoutError):
            raise web.HTTPServiceUnavailable(text="Core is unavailable.\n")
        try:
            await ws.prepare(request)
            await relay(reader, writer, ws.send_bytes, ws.receive_bytes)
        finally:
            writer.close()
            await ws.close()
    finally:
        active.discard(ws)
    return ws


def application():
    app = web.Application(client_max_size=262144)
    app.router.add_get("/", landing)
    app.router.add_get("/{name:theme|landing}.css", stylesheet)
    app.router.add_static("/fonts", ROOT / "public" / "fonts")
    app.router.add_static("/assets", ROOT / "public" / "assets")
    app.router.add_get("/healthz", health)
    app.router.add_get("/downloads/peer", download_peer)
    app.router.add_get("/downloads/qbit-peer.zip", download_peer)
    app.router.add_get("/p2p/{network}", peer)
    return app


if __name__ == "__main__":
    web.run_app(application(), host="0.0.0.0", port=8080, access_log=None)
