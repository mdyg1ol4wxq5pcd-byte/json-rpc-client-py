# -*- coding: utf-8 -*-
"""Drive a JSON-RPC endpoint. Uses a fake transport so it runs offline; swap in
`http_transport(url)` to hit a real node."""
from json_rpc_client_py import JsonRpc, http_transport  # noqa: F401


def fake_node(payload):
    """Pretend to be an Ethereum JSON-RPC node."""
    canned = {
        "eth_blockNumber": "0x12a4b7c",
        "eth_gasPrice": "0x3b9aca00",
        "eth_chainId": "0x1",
    }
    reqs = payload if isinstance(payload, list) else [payload]
    resp = [{"jsonrpc": "2.0", "id": r["id"],
             "result": canned.get(r["method"], "0x0")} for r in reqs]
    return resp if isinstance(payload, list) else resp[0]


rpc = JsonRpc(fake_node)

print("block:", rpc.call("eth_blockNumber"))

block, gas, chain = rpc.batch(["eth_blockNumber", "eth_gasPrice", "eth_chainId"])
print("batch -> block:", block, "gas:", gas, "chain:", chain)

# Real usage:
#   rpc = JsonRpc(http_transport("https://cloudflare-eth.com"))
#   print(rpc.call("eth_blockNumber"))
