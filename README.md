# json-rpc-client-py

A tiny **JSON-RPC 2.0** client with batching. It speaks the wire format
(auto-incrementing ids, `error` objects, batch arrays) and nothing else.

The **transport is injected** — any callable that takes a request payload and
returns the decoded response — so the protocol logic is testable without a
network, and you can plug in `requests`, `aiohttp`, or the bundled stdlib
`http_transport`.

## Usage

```python
from json_rpc_client_py import JsonRpc, http_transport

rpc = JsonRpc(http_transport("https://cloudflare-eth.com"))

block = rpc.call("eth_blockNumber")

# one round-trip for several calls; results come back in request order
bal, code = rpc.batch([
    ("eth_getBalance", ["0xabc...", "latest"]),
    ("eth_getCode",    ["0xdef...", "latest"]),
])
```

A JSON-RPC `error` object is raised as `JsonRpcError` (with `.code`, `.message`, `.data`).

## Injecting a transport

A transport is just `payload -> response`. This makes testing trivial:

```python
def fake(req):
    return {"jsonrpc": "2.0", "id": req["id"], "result": "0x10"}

assert JsonRpc(fake).call("eth_blockNumber") == "0x10"
```

Batch responses are matched back to requests **by id**, so a server is free to
reorder them.

## API

| Member | Description |
|--------|-------------|
| `JsonRpc(transport)` | wrap a `payload -> response` callable |
| `.call(method, params=None)` | single request → result (raises on error) |
| `.batch(calls)` | list of `(method, params)` or `method` → results in order |
| `JsonRpcError` | raised from a JSON-RPC `error` object |
| `http_transport(url, *, headers=None, timeout=30)` | stdlib POST transport |

## Tests

```bash
pip install pytest
pytest -q
```

## License

MIT
