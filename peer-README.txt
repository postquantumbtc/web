Qbitcoin peer bridge

Download and extract Qbitcoin Core for your OS. Use v0.1.2 or newer to mine:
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

2. Connect your local node in terminal 2.

    source .venv-peer/bin/activate
    ./qbit start
    ./qcli addnode 127.0.0.1:19338 add
    ./qcli getconnectioncount
    ./qcli getblockchaininfo

Run addnode once per node session. Wait for at least one connection and
for initialblockdownload to read false.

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
