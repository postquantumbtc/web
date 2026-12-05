Qbitcoin peer bridge

This client connects your running Qbitcoin Core node through Cloudflare over
WSS on port 443. Use Python 3.10 or newer. Extract this archive and run:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python peer.py --network main

On Windows, use .venv\Scripts\python.exe in place of .venv/bin/python.

In another terminal, use the qbit-cli from your Qbitcoin installation:

    qbit-cli -chain=main addnode "127.0.0.1:19338" add
    qbit-cli -chain=main getpeerinfo

For Chernobyl, run the bridge with --network chernobyl and use:

    qbit-cli -chain=chernobyl addnode "127.0.0.1:49338" add
    qbit-cli -chain=chernobyl getpeerinfo

Leave the bridge running. It prints the Cloudflare address used for TLS.
Your node connects to the loopback listener shown above. To reconnect on
node startup, add the loopback peer with addnode= under the matching chain
section in qbitcoin.conf. This client requires no wallet, seed or RPC password.
