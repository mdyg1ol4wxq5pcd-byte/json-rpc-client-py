# -*- coding: utf-8 -*-
"""json-rpc-client — a tiny JSON-RPC 2.0 client with batching.

Speaks the JSON-RPC 2.0 wire format (auto-incrementing ids, ``error`` objects,
batch arrays) and nothing else. The **transport is injected** — any callable
that takes a request payload and returns the decoded response — so the protocol
logic is testable without a network, and you can plug in ``requests``,
``aiohttp``, or the bundled stdlib :func:`http_transport`.

    rpc = JsonRpc(http_transport("https://cloudflare-eth.com"))
    block = rpc.call("eth_blockNumber")
    bal, code = rpc.batch([
        ("eth_getBalance", ["0xabc...", "latest"]),
        ("eth_getCode",    ["0xdef...", "latest"]),
    ])

A JSON-RPC ``error`` object is raised as :class:`JsonRpcError`.
"""
from __future__ import annotations

import itertools
import json
import urllib.request
from typing import Any, Callable, Sequence, Union

__all__ = ["JsonRpc", "JsonRpcError", "http_transport"]

Transport = Callable[[Union[dict, list]], Union[dict, list]]
Call = Union[str, "tuple[str, Sequence[Any]]"]


class JsonRpcError(Exception):
    def __init__(self, code: int | None, message: str, data: Any = None):
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.message = message
        self.data = data


class JsonRpc:
    def __init__(self, transport: Transport):
        self._transport = transport
        self._ids = itertools.count(1)

    def call(self, method: str, params: Sequence[Any] | None = None) -> Any:
        """Make a single request and return its ``result`` (or raise)."""
        rid = next(self._ids)
        req = {"jsonrpc": "2.0", "id": rid, "method": method,
               "params": list(params) if params else []}
        return self._result(self._transport(req), rid)

    def batch(self, calls: Sequence[Call]) -> list[Any]:
        """Send several calls in one request. Returns results **in request
        order** (responses are matched back by id, which the spec lets a server
        reorder). Raises on the first errored member."""
        reqs, ids = [], []
        for c in calls:
            method, params = (c if isinstance(c, tuple) else (c, []))
            rid = next(self._ids)
            ids.append(rid)
            reqs.append({"jsonrpc": "2.0", "id": rid, "method": method,
                         "params": list(params) if params else []})
        resp = self._transport(reqs)
        if not isinstance(resp, list):
            raise ValueError("batch response was not a JSON array")
        by_id = {r.get("id"): r for r in resp}
        return [self._result(by_id[i], i) for i in ids]

    @staticmethod
    def _result(resp: dict, rid: int) -> Any:
        if resp.get("error"):
            e = resp["error"]
            raise JsonRpcError(e.get("code"), e.get("message", ""), e.get("data"))
        if resp.get("id") != rid:
            raise ValueError(f"response id {resp.get('id')} != request id {rid}")
        return resp.get("result")


def http_transport(url: str, *, headers: dict | None = None,
                   timeout: float = 30) -> Transport:
    """A urllib-based POST transport for :class:`JsonRpc`."""
    hdr = {"Content-Type": "application/json"}
    hdr.update(headers or {})

    def send(payload):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=hdr, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    return send
