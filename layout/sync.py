"""Package the shared QBitcoin layout for the independently deployed applications."""

import argparse
import hashlib
import re
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

WEB = Path(__file__).resolve().parents[1]
WORKSPACE = WEB.parent
SITES = {
    "web": (WEB / "index.html", WEB / "public/assets", "https://postquantumbtc.org/"),
    "explorer": (WORKSPACE / "explorer/web/index.html", WORKSPACE / "explorer/web/brand", "https://explorer.postquantumbtc.org/"),
    "wallet": (WORKSPACE / "wallet/index.html", WORKSPACE / "wallet/public/brand", "https://wallet.postquantumbtc.org/"),
    "swap": (WORKSPACE / "swap/index.html", WORKSPACE / "swap/public/brand", "https://swap.postquantumbtc.org/"),
}


def site_layout(site, *, home_page=True):
    origin = SITES[site][2]
    external = ' target="_blank" rel="noopener noreferrer"' if site == "wallet" else ""
    links = {}
    for name, (_, _, target) in SITES.items():
        if name == site:
            current = "#main" if site in ("wallet", "swap") else "/"
            links[name] = f'href="{current}"' + (' aria-current="page"' if home_page else '')
        else:
            links[name] = f'href="{target}"'
    links["home_link"] = 'href="/"' if site == "web" else f'href="{SITES["web"][2]}"'
    links["blog_url"] = "/blog/" if site == "web" else SITES["web"][2] + "blog/"
    links["mac_download"] = (
        '        <a class="site-mac" href="https://github.com/postquantumbtc/miner/releases/latest/download/'
        'Qbitcoin-Miner-macOS-arm64.dmg" aria-label="Start on Mac — download Qbitcoin Miner for Apple silicon">'
        'Start on Mac</a>\n' if site == "web" else ""
    )
    template = Template((WEB / "layout/site.html").read_text())
    layout = template.substitute(
        links, assets="/assets" if site == "web" else "/brand", external=external, host=urlsplit(origin).hostname
    )
    return layout.split("<!-- content -->")


def pages(site):
    index, assets, _ = SITES[site]
    html = index.read_text()
    for part, fragment in zip(("header", "footer"), site_layout(site)):
        start = f"    <!-- shared {part} -->\n"
        end = f"    <!-- end shared {part} -->"
        before, after = html.split(start)
        _, after = after.split(end)
        html = before + start + fragment.strip("\n") + "\n" + end + after
    if site != "web":
        public = index.parent if site == "explorer" else index.parent / "public"
        def version(match):
            attr, url = match.groups()
            path = (WEB / "public/assets" / Path(url).name) if url.startswith("/brand/layout.") else public / url.lstrip("/")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
            return f'{attr}="{url}?v={digest}"'
        html = re.sub(r'(href|src)="(/[^"?]+\.(?:css|js))(?:\?v=[0-9a-f]+)?"', version, html)
        for name in ("layout.css", "layout.js"):
            yield assets / name, (WEB / "public/assets" / name).read_bytes()
    yield index, html.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report files that need synchronization.")
    parser.add_argument("--site", choices=SITES, help="Package one application.")
    args = parser.parse_args()
    stale = []
    for site in [args.site] if args.site else SITES:
        for path, content in pages(site):
            if path.exists() and path.read_bytes() == content:
                continue
            if args.check:
                stale.append(str(path.relative_to(WORKSPACE)))
            else:
                path.write_bytes(content)
    if stale:
        raise SystemExit("Layout updates required in " + ", ".join(stale))


if __name__ == "__main__":
    main()
