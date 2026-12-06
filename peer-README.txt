Qbitcoin peer bridge

Download and extract Qbitcoin Core for your OS. Use v0.1.3 or newer to mine:
https://github.com/postquantumbtc/qbitcoin/releases/latest
Open both terminals in the extracted Core folder containing qpeer, qcli
and qbit. Mainnet is the default. Check python3 --version for Python 3.10
or newer. If it is older, use your installed version to create the
environment, for example python3.14 -m venv .venv-peer.

1. Start the bridge in terminal 1. Leave it running.

    python3 -m venv .venv-peer
    source .venv-peer/bin/activate
    python -m pip install -r contrib/peer/requirements.txt
    ./qpeer

Create the environment and install the dependency once. On later starts,
activate the environment and run ./qpeer again.

2. Configure your local Core node once.

Open qbitcoin.conf in your Qbitcoin data folder. The default is
~/Library/Application Support/Qbitcoin/ on macOS, ~/.qbitcoin/ on Linux,
and %LOCALAPPDATA%\Qbitcoin\ on Windows (or %APPDATA%\Qbitcoin\ if you
already use that folder). Add the setting under the existing [main]
section, or create this section:

    [main]
    connect=127.0.0.1:19338

If you previously set networkactive=0 under [main], change it to 1.

While the public Mainnet is at height 0, add this line under [main] too:

    bootstrapmining=1

Core v0.1.3 needs this for the first template when the genesis timestamp
is over a day old. It also allows offline templates. Check the connected
peer below, then remove the setting and restart Core after block 1 arrives.
If you ran a node before the Mainnet reset, check your first block before
connecting. See the instructions for joining the reset Mainnet:
https://github.com/postquantumbtc/qbitcoin/blob/main/doc/qbitcoin-networks.md#joining-the-reset-mainnet

If your node is already running, use ./qcli stop and wait for it to exit.
Start your node in terminal 2:

    source .venv-peer/bin/activate
    ./qbit start
    ./qcli getpeerinfo
    ./qcli getblocktemplate '{"rules":["segwit"]}'

Wait for a peer at 127.0.0.1:19338 with a negotiated version and pingtime.
The template's previousblockhash should match data.node_hash at
https://explorer.postquantumbtc.org/api/v1/network. At genesis the
template height is 1 and initialblockdownload can still read true.

3. Mine to your own address in terminal 2.

    ./qbit mine YOUR_MAINNET_ADDRESS

Replace YOUR_MAINNET_ADDRESS with your own qbc1z… receiving address.
The miner prints the accepted block hash. Use --blocks N to mine more.

Chernobyl

Use ./qpeer --network chernobyl in terminal 1. In terminal 2 use:

    ./qbit --network chernobyl start
    ./qcli --network chernobyl addnode 127.0.0.1:49338 add
    ./qcli --network chernobyl getconnectioncount
    ./qcli --network chernobyl getblockchaininfo
    ./qbit --network chernobyl mine YOUR_CHERNOBYL_ADDRESS

Use your own chernobyl1z… address after the node has synchronized.

Using the standalone bridge in this ZIP

To run terminal 1 from the extracted peer ZIP instead, use its own files:

    python3 -m venv .venv-peer
    source .venv-peer/bin/activate
    python -m pip install -r requirements.txt
    python peer.py

Keep terminal 2 in the Core folder. If you only created the environment
in the peer ZIP folder, use your Python 3.10+ interpreter to run qcli and
qbit in terminal 2 (for example, python3 qcli getconnectioncount).

Windows PowerShell

Create the environment with py -3 -m venv .venv-peer and activate it with
.\.venv-peer\Scripts\Activate.ps1 in each terminal using that environment.
Run python qpeer, python qcli and python qbit with the same arguments.
To check the template in PowerShell, use:

    '{"rules":["segwit"]}' | python qcli -stdin getblocktemplate
