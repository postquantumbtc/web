"""Check website navigation, structured article data and live analytics updates."""
import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime
from html import escape
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from aiohttp.test_utils import TestClient, TestServer
from aiohttp import web

from server import application


class Website(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = TestClient(TestServer(application()))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def test_blog_navigation_and_jsonld(self):
        home = await (await self.client.get("/")).text()
        self.assertIn('href="mailto:hello@postquantumbtc.org"', home)
        self.assertIn("Apple’s Neural Engine", home)
        listing = await (await self.client.get("/blog/")).text()
        post_paths = re.findall(r'<h2><a href="(/blog/[^"]+)">', listing)
        self.assertIn("/blog/why-should-we-move-our-assets-to-qbit/", post_paths)
        self.assertIn("/blog/why-we-chose-the-apple-neural-engine-for-qbit-mining/", post_paths)
        self.assertEqual(len(post_paths), len(set(post_paths)))
        pages = [home, listing]
        published = []
        for post_path in post_paths:
            with self.subTest(post=post_path):
                response = await self.client.get(post_path)
                self.assertEqual(response.status, 200)
                html = await response.text()
                pages.append(html)
                [embedded] = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
                [data_path] = re.findall(r'<link rel="alternate" type="application/ld\+json" href="([^"]+)">', html)
                self.assertEqual(data_path, post_path.rstrip("/") + ".jsonld")
                data = await (await self.client.get(data_path)).json(content_type="application/ld+json")
                self.assertEqual(json.loads(embedded), data)
                self.assertEqual((data["@context"], data["@type"]), ("https://schema.org", "BlogPosting"))
                self.assertEqual(urlsplit(data["mainEntityOfPage"]["@id"]).path, post_path)
                self.assertIn(f'<link rel="canonical" href="{data["url"]}">', html)
                self.assertIn(f'<h1>{escape(data["headline"])}</h1>', html)
                published.append(datetime.fromisoformat(data["datePublished"]))
                for section in data["hasPart"]:
                    for paragraph in section["text"].split("\n\n"):
                        self.assertIn(paragraph, data["articleBody"])
                        self.assertIn(f"<p>{escape(paragraph)}</p>", html)
        self.assertEqual(published, sorted(published, reverse=True))
        for page in pages:
            header = page.split("</header>", 1)[0]
            self.assertEqual(header.count('class="site-mac"'), 1)
            self.assertLess(header.index('class="site-mac"'), header.index('class="site-github"'))
            self.assertIn('https://github.com/postquantumbtc/miner/releases/latest/download/Qbitcoin-Miner-macOS-arm64.dmg', header)
            self.assertIn('<a href="/blog/">Blog</a>', page.split("<footer", 1)[1])
            self.assertEqual(page.count('src="/analytics.js"'), 1)
            self.assertNotIn("googletagmanager.com", page)
        for path in ("/blog/", *post_paths):
            redirect = await self.client.get(path[:-1] + "?ref=home", allow_redirects=False)
            self.assertEqual(redirect.status, 301)
            self.assertEqual(redirect.headers["Location"], path + "?ref=home")

    async def test_miner_gateway_preserves_binary_blocks_and_conditional_work(self):
        block = b"x" * 300_000

        async def upstream(request):
            if request.method == "POST":
                self.assertEqual(await request.read(), block)
                self.assertEqual(request.content_type, "application/octet-stream")
                return web.json_response({"state": "active"})
            self.assertEqual(request.headers.get("If-None-Match"), '"tip"')
            return web.Response(status=304, headers={"ETag": '"tip"'})

        app = web.Application()
        app.router.add_post("/miner/v1/aden/blocks", upstream)
        app.router.add_get("/miner/v1/main/work", upstream)
        origin = TestServer(app)
        await origin.start_server()
        self.addAsyncCleanup(origin.close)
        with patch("server.MINER_ORIGIN", str(origin.make_url("/")).rstrip("/")):
            sent = await self.client.post("/miner/v1/aden/blocks", data=block)
            self.assertEqual(await sent.json(), {"state": "active"})
            cached = await self.client.get("/miner/v1/main/work", headers={"If-None-Match": '"tip"'})
            self.assertEqual((cached.status, cached.headers.get("ETag")), (304, '"tip"'))
            self.assertEqual((await self.client.get("/miner/v1/main/stop")).status, 404)

    async def test_sitemap_lists_canonical_html_pages(self):
        origin = "https://postquantumbtc.org"
        robots = await self.client.get("/robots.txt")
        self.assertEqual(robots.content_type, "text/plain")
        self.assertIn(f"Sitemap: {origin}/sitemap.xml", (await robots.text()).splitlines())
        response = await self.client.get("/sitemap.xml")
        self.assertEqual(response.content_type, "application/xml")
        sitemap = ET.fromstring(await response.read())
        namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        self.assertEqual(sitemap.tag, namespace + "urlset")
        urls = [entry.findtext(namespace + "loc") for entry in sitemap.findall(namespace + "url")]
        listing = await (await self.client.get("/blog/")).text()
        paths = ["/", "/blog/", *re.findall(r'<h2><a href="(/blog/[^"]+)">', listing)]
        self.assertCountEqual(urls, [origin + path for path in paths])
        for url in urls:
            page = await self.client.get(urlsplit(url).path, allow_redirects=False)
            self.assertEqual(page.status, 200)
            self.assertIn(f'<link rel="canonical" href="{url}">', await page.text())

    async def test_analytics_follows_live_file_replacements(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "analytics.js"
            with patch("server.ANALYTICS_FILE", path):
                for content in (None, "/* first */", "/* second */", None):
                    if content is None:
                        path.unlink(missing_ok=True)
                    else:
                        new = path.with_suffix(".new")
                        new.write_text(content)
                        new.replace(path)
                    response = await self.client.get("/analytics.js")
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.content_type, "application/javascript")
                    self.assertEqual(response.headers["Cache-Control"], "no-store")
                    self.assertEqual(await response.text(), content or "")
