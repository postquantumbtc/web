"""Serve the organization page and relay Qbitcoin P2P from the Cloudflare edge."""
import asyncio
import hashlib
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

from aiohttp import ClientError, ClientSession, ClientTimeout, web
from blog.render import blog_documents
from transport import DOMAIN, NETWORKS, PROTOCOL, ROOT, cloudflare_address, relay

MAX_PEERS = 72
MINER_HTTP = web.AppKey("miner_http", ClientSession)
MINER_ORIGIN = "http://srv-captain--qbit-miner:8080"
active = set()
ANALYTICS_FILE = Path("/etc/qbit-web/analytics.js")
PAGE_HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'self'; font-src 'self'; "
        "img-src 'self' https://www.googletagmanager.com https://*.google-analytics.com; "
        "script-src 'self' https://www.googletagmanager.com; "
        "connect-src https://www.googletagmanager.com https://*.google-analytics.com https://*.google.com; "
        "frame-src https://www.googletagmanager.com; frame-ancestors 'none'; base-uri 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
}


def version_assets(html):
    def version(match):
        attr, url = match.groups()
        digest = hashlib.sha256((ROOT / "public" / url.lstrip("/")).read_bytes()).hexdigest()[:12]
        return f'{attr}="{url}?v={digest}"'
    return re.sub(r'(href|src)="(/(?:assets/[^"?]+|(?:theme|landing)\.css))"',
                  version, html)


def sitemap_xml(pages):
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path, (_, mime) in pages.items():
        if mime == "text/html":
            entry = ET.SubElement(root, "url")
            ET.SubElement(entry, "loc").text = f"https://{DOMAIN}{path}"
    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


@lru_cache(maxsize=1)
def site_documents():
    pages = {"/": ((ROOT / "index.html").read_text(), "text/html"), **blog_documents()}
    pages["/sitemap.xml"] = (sitemap_xml(pages), "application/xml")
    pages["/robots.txt"] = (f"Sitemap: https://{DOMAIN}/sitemap.xml\n", "text/plain")
    return {path: (version_assets(text) if mime == "text/html" else text, mime)
            for path, (text, mime) in pages.items()}


async def document(request):
    text, mime = site_documents()[request.path]
    return web.Response(text=text, content_type=mime, headers=PAGE_HEADERS)


async def directory_redirect(request):
    url = request.rel_url.with_path(request.path + "/").with_query(request.rel_url.query)
    raise web.HTTPMovedPermanently(location=str(url))


async def analytics(request):
    try:
        script = await asyncio.to_thread(ANALYTICS_FILE.read_bytes)
    except FileNotFoundError:
        script = b""
    return web.Response(body=script, content_type="application/javascript",
                        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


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


async def miner_session(app):
    async with ClientSession(timeout=ClientTimeout(total=18)) as client:
        app[MINER_HTTP] = client
        yield


async def mining(request):
    headers = {}
    if tag := request.headers.get("If-None-Match"):
        headers["If-None-Match"] = tag
    block = None
    if request.method == "POST":
        if request.content_type != "application/octet-stream":
            raise web.HTTPUnsupportedMediaType(text="Send a binary block.")
        block = await request.clone(client_max_size=4_000_001).read()
        headers["Content-Type"] = "application/octet-stream"
    # The router limits both the network and the operation; callers cannot select the upstream.
    try:
        async with request.app[MINER_HTTP].request(
            request.method, MINER_ORIGIN + request.path, headers=headers, data=block, allow_redirects=False
        ) as response:
            public = {key: response.headers[key] for key in ("Content-Type", "ETag") if key in response.headers}
            public["Cache-Control"] = "no-store"
            return web.Response(status=response.status, headers=public, body=await response.read())
    except (ClientError, asyncio.TimeoutError) as exc:
        raise web.HTTPServiceUnavailable(text="Mining service is reconnecting.") from exc


def application():
    app = web.Application(client_max_size=262144)
    app.cleanup_ctx.append(miner_session)
    mining_prefix = "/miner/v1/{network:main|aden}"
    app.router.add_get(mining_prefix + "/work", mining)
    app.router.add_post(mining_prefix + "/blocks", mining)
    app.router.add_get(mining_prefix + "/blocks/{hash:[0-9a-f]{64}}", mining)
    for path in site_documents():
        app.router.add_get(path, document)
        if path != "/" and path.endswith("/"):
            app.router.add_get(path.rstrip("/"), directory_redirect)
    app.router.add_get("/analytics.js", analytics)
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
