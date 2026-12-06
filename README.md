# QBIT Web

This service serves the Qbitcoin landing page, the peer client download and a WebSocket bridge to Qbitcoin mainnet and Aden. [Production site](https://postquantumbtc.org/) · [Core](https://github.com/postquantumbtc/qbitcoin)

Build and run the service with `docker build -t qbit-web .` and `docker run --rm -p 8080:8080 qbit-web`. The landing page is at `/`, the readiness endpoint at `/healthz` and the client archive at `/downloads/peer`. A deployment that accepts peers needs the corresponding private Core services and an HTTPS origin behind Cloudflare. [Peer setup](peer-README.txt)

The interface bundles the [QBIT Explorer stylesheet and DM Sans font](https://github.com/postquantumbtc/explorer/tree/main/web) locally. The font license is in `public/fonts/OFL.txt`.

The shared header and footer live in `layout/site.html`. Their styles and navigation behavior live in `public/assets/layout.css` and `layout.js`. Run `python3 layout/sync.py` with the four project checkouts side by side, then use `python3 layout/sync.py --check` to verify the packaged layouts. Each service serves its own assets. The loopback previews use ports 4173 for the website, 8788 for the explorer, 3000 for the wallet and 8080 for swap.
