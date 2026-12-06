"""Package the shared QBitcoin layout for the independently deployed applications."""

import argparse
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


def pages(site):
    index, assets, origin = SITES[site]
    external = ' target="_blank" rel="noopener noreferrer"' if site == "wallet" else ""
    links = {}
    for name, (_, _, target) in SITES.items():
        if name == site:
            current = "#main" if site in ("wallet", "swap") else "/"
            links[name] = f'href="{current}" aria-current="page"'
        else:
            links[name] = f'href="{target}"{external}'
    links["home_link"] = 'href="/"' if site == "web" else f'href="{SITES["web"][2]}"{external}'
    template = Template((WEB / "layout/site.html").read_text())
    layout = template.substitute(
        links, assets="/assets" if site == "web" else "/brand", external=external, host=urlsplit(origin).hostname
    )
    html = index.read_text()
    for part, fragment in zip(("header", "footer"), layout.split("<!-- content -->")):
        start = f"    <!-- shared {part} -->\n"
        end = f"    <!-- end shared {part} -->"
        before, after = html.split(start)
        _, after = after.split(end)
        html = before + start + fragment.strip("\n") + "\n" + end + after
    yield index, html.encode()
    if site != "web":
        for name in ("layout.css", "layout.js"):
            yield assets / name, (WEB / "public/assets" / name).read_bytes()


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
