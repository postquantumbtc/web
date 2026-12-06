Qbitcoin peer bridge

Use this ZIP to connect your own Qbitcoin Core node to the public network.
Mainnet is the default. Aden is the test network.

1. Open the two folders

   In Terminal 1, extract this peer ZIP and open the folder containing
   peer.py and requirements.txt.

   In Terminal 2, download and extract the Core binary archive for your
   operating system. Open the folder containing qbit, qcli, qpeer, and bin. On Apple
   Silicon, choose the archive ending in macos-arm64.tar.gz.
   https://github.com/postquantumbtc/qbitcoin/releases/latest

   On macOS, type cd followed by a space, drag the corresponding folder from
   Finder into each terminal, and press Return. Use Python 3.10 or newer.
   Windows PowerShell commands appear below.

2. Start the bridge in Terminal 1 (peer ZIP folder)

   On macOS or Linux, check python3 --version. If your newer Python is
   installed as python3.14, use that name on the first line.

    python3 -m venv .venv-peer
    source .venv-peer/bin/activate
    python -m pip install -r requirements.txt
    python peer.py

   Wait for "Local peer for main: 127.0.0.1:19338" and leave Terminal 1 open.
   This address belongs to the bridge on your computer. On later starts,
   activate the same environment and run python peer.py again.

3. Start Core in Terminal 2 (Core folder), then add the peer

   The Core launchers use python3. If a newer interpreter has a different name
   on your machine, use it here too, for example python3.14 qbit start and
   python3.14 qcli getpeerinfo. The bridge environment belongs to Terminal 1.

    ./qbit start

   Wait for "Qbitcoin main ready (127.0.0.1:9332)." On a fresh Mac this
   creates ~/Library/Application Support/Qbitcoin/ and starts the node.
   The default settings work without creating qbitcoin.conf yourself.

    ./qcli addnode 127.0.0.1:19338 add
    ./qcli getpeerinfo
    ./qcli getblockchaininfo

   A connected peer has addr 127.0.0.1:19338 and a version greater than zero.
   If getpeerinfo shows [], keep the bridge open, wait a few seconds, and
   check again. To confirm synchronization, compare the local bestblockhash
   with data.node_hash in the public network status.
   https://explorer.postquantumbtc.org/api/v1/network

   To stop Core, run ./qcli stop. After starting Core again, repeat addnode
   once or use the optional setting below.

Reconnect automatically after a restart (optional)

   After the first start, create or edit qbitcoin.conf in the Core data
   folder. Add the line to the existing [main] section, or create that
   section if it is missing.

    [main]
    addnode=127.0.0.1:19338

   macOS    ~/Library/Application Support/Qbitcoin/
   Linux    ~/.qbitcoin/
   Windows  %LOCALAPPDATA%\Qbitcoin\ or %APPDATA%\Qbitcoin\ for an
            existing installation there

   Restart Core to apply the setting and keep the bridge running. addnode=
   allows Core to connect to other peers too. If an old connect= line limited
   outgoing connections to this bridge, replace it with addnode= to allow
   other peers. If you previously set networkactive=0, change it to 1.

Aden testnet

   In Terminal 1, use the environment from step 2 in the peer ZIP folder.

    python peer.py --network aden

   In Terminal 2, use the Core folder.

    ./qbit --network aden start
    ./qcli --network aden addnode 127.0.0.1:49338 add
    ./qcli --network aden getpeerinfo
    ./qcli --network aden getblockchaininfo

   For automatic reconnection, put addnode=127.0.0.1:49338 under [aden].
   Compare the local bestblockhash with the Aden network status.
   https://explorer.postquantumbtc.org/aden/api/v1/network

Windows PowerShell

   Use the two folders from step 1. Check that py -3 --version reports
   Python 3.10 or newer. In the first window, run these commands in the
   peer ZIP folder.

    py -3 -m venv .venv-peer
    .\.venv-peer\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv-peer\Scripts\python.exe peer.py

   In the second window, run these commands in the Core folder. Wait
   for the ready message before running addnode.

    py -3 qbit start
    py -3 qcli addnode 127.0.0.1:19338 add
    py -3 qcli getpeerinfo
    py -3 qcli getblockchaininfo

   For Aden, add --network aden immediately after peer.py, qbit, and qcli.
   Use 127.0.0.1:49338 in the addnode command.

Authorized mining

   To check the signed genesis, run ./qcli getblockhash 0 on Mainnet or
   ./qcli --network aden getblockhash 0 on Aden. The expected hashes are at
   https://github.com/postquantumbtc/qbitcoin/blob/main/doc/qbitcoin-networks.md

   After synchronization, an authorized miner can run one of these commands
   in Terminal 2. Use your own receiving address and registered miner key.

   Mainnet (qbc1z… receiving address)

    ./qbit mine YOUR_MAINNET_ADDRESS --miner-key miner.private.pem

   Aden (aden1z… receiving address)

    ./qbit --network aden mine YOUR_ADEN_ADDRESS --miner-key miner.private.pem

   The command prints the accepted block hash and exits. Use --blocks N
   to mine more.

   bootstrapmining=1 is a launch setting for the initial authorized miner
   producing a new chain's first block. A node joining an existing chain
   uses the normal connection steps, even when its local height starts at 0.
   See the Core guide for mining commands and registration.
   https://github.com/postquantumbtc/qbitcoin#mining-with-a-registered-key
