"""Exercise the deployment's Cloudflare gate and binary relay without a public listener."""
import asyncio
import socket
import unittest
from unittest.mock import patch
from aiohttp.test_utils import TestClient, TestServer

from server import application
from peer import edge_socket
from transport import DOMAIN, PROTOCOL


class Peers(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = TestClient(TestServer(application()))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def test_direct_peer_is_rejected(self):
        for headers in ({}, {"Host": DOMAIN, "X-Qbit-Edge": "127.0.0.1"},
                        {"Host": DOMAIN, "X-Qbit-Edge": "173.245.48.1", "X-Forwarded-Proto": "http"},
                        {"Host": "other.example", "X-Qbit-Edge": "173.245.48.1", "X-Forwarded-Proto": "https"}):
            response = await self.client.get("/p2p/main", headers=headers)
            self.assertEqual(response.status, 403)
        self.assertEqual((await self.client.head("/")).status, 200)

    async def test_both_fixed_core_targets_relay_binary(self):
        async def echo(reader, writer):
            try:
                while data := await reader.read(4096):
                    writer.write(data)
                    await writer.drain()
            finally:
                writer.close()

        listener = await asyncio.start_server(echo, "127.0.0.1", 0)
        open_stream = asyncio.open_connection
        async with listener:
            for net, port in (("main", 9333), ("chernobyl", 49333)):
                async def local_core(host, requested_port):
                    self.assertEqual((host, requested_port), ("srv-captain--qbit-core-" + net, port))
                    return await open_stream("127.0.0.1", listener.sockets[0].getsockname()[1])

                headers = {"Host": DOMAIN, "X-Qbit-Edge": "2606:4700::1", "X-Forwarded-Proto": "https"}
                with patch("server.asyncio.open_connection", local_core):
                    async with self.client.ws_connect("/p2p/" + net, headers=headers, protocols=[PROTOCOL]) as ws:
                        await ws.send_bytes(bytes(range(256)) * 512)
                        received = bytearray()
                        while len(received) < 131072:
                            received.extend(await asyncio.wait_for(ws.receive_bytes(), 3))
                        self.assertEqual(received, bytes(range(256)) * 512)

    async def test_client_rejects_mixed_dns_before_connecting(self):
        loop = asyncio.get_running_loop()
        addresses = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443))
                     for ip in ("173.245.48.1", "192.0.2.5")]
        with patch.object(loop, "getaddrinfo", return_value=addresses), patch.object(loop, "sock_connect") as dial:
            with self.assertRaisesRegex(OSError, "exclusively to Cloudflare"):
                await edge_socket()
            dial.assert_not_called()


if __name__ == "__main__":
    unittest.main()
