# QBIT Web

This service serves the Qbitcoin landing page, the peer client download and a WebSocket bridge to Qbitcoin mainnet and Aden. [Production site](https://postquantumbtc.org/) · [Core](https://github.com/postquantumbtc/qbitcoin)

The project roadmap covers open mining on Apple’s Neural Engine and planned support for additional NPUs. The shared footer links to the blog on all pages. For project inquiries, email [hello@postquantumbtc.org](mailto:hello@postquantumbtc.org).

Build and run the service with `docker build -t qbit-web .` and `docker run --rm -p 8080:8080 qbit-web`. The landing page is at `/`, the readiness endpoint at `/healthz` and the client archive at `/downloads/peer`. A deployment that accepts peers needs the corresponding private Core services and an HTTPS origin behind Cloudflare. [Peer setup](peer-README.txt)

The interface bundles the [QBIT Explorer stylesheet and DM Sans font](https://github.com/postquantumbtc/explorer/tree/main/web) locally. The font license is in `public/fonts/OFL.txt`.

The shared header and footer live in `layout/site.html`. Their styles and navigation behavior live in `public/assets/layout.css` and `layout.js`. Run `python3 layout/sync.py` with the four project checkouts side by side, then use `python3 layout/sync.py --check` to verify the packaged layouts. Each service serves its own assets. The loopback previews use ports 4173 for the website, 8788 for the explorer, 3000 for the wallet and 8080 for swap.

## Analytics

The home page and blog load `/analytics.js`. The web service reads `/etc/qbit-web/analytics.js` on each request and serves it with `Cache-Control: no-store`. An absent or empty file disables tracking.

On the production host, edit `/opt/qbit/web-config/analytics.js` to change the container ID or its initialization code. CapRover mounts that directory read-only at `/etc/qbit-web` in the web service. Replacing the file takes effect on the next page load and survives application deployments. Publish changes to tags and triggers in Google Tag Manager.

For a new installation, use `config/analytics.js` to seed the mounted directory once. This command starts a local preview on port 4173 with the sample configuration.

```sh
docker run --rm -p 4173:8080 --mount "type=bind,source=$PWD/config,target=/etc/qbit-web,readonly" qbit-web
```

## Blog

Each `blog/*.jsonld` file supplies one English article. The index at `/blog/` lists articles by publication date, newest first. Each article includes its Schema.org `BlogPosting` data and links to a standalone `.jsonld` file with the same content.
