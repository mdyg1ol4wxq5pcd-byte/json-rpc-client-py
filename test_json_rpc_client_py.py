# -*- coding: utf-8 -*-
import pytest

from json_rpc_client_py import JsonRpc, JsonRpcError


def test_single_call_returns_result():
    seen = {}

    def transport(req):
        seen.update(req)
        return {"jsonrpc": "2.0", "id": req["id"], "result": "0x10"}

    rpc = JsonRpc(transport)
    assert rpc.call("eth_blockNumber") == "0x10"
    assert seen["method"] == "eth_blockNumber"
    assert seen["params"] == []
    assert seen["jsonrpc"] == "2.0"


def test_params_passed_through():
    def transport(req):
        return {"jsonrpc": "2.0", "id": req["id"], "result": req["params"]}

    rpc = JsonRpc(transport)
    assert rpc.call("eth_getBalance", ["0xabc", "latest"]) == ["0xabc", "latest"]


def test_ids_increment():
    ids = []

    def transport(req):
        ids.append(req["id"])
        return {"jsonrpc": "2.0", "id": req["id"], "result": None}

    rpc = JsonRpc(transport)
    rpc.call("a"); rpc.call("b"); rpc.call("c")
    assert ids == [1, 2, 3]


def test_error_raises():
    def transport(req):
        return {"jsonrpc": "2.0", "id": req["id"],
                "error": {"code": -32601, "message": "Method not found"}}

    rpc = JsonRpc(transport)
    with pytest.raises(JsonRpcError) as ei:
        rpc.call("nope")
    assert ei.value.code == -32601
    assert "Method not found" in ei.value.message


def test_batch_orders_by_request_even_if_reordered():
    def transport(reqs):
        # respond in REVERSE order to prove we match by id
        return [{"jsonrpc": "2.0", "id": r["id"], "result": r["method"]}
                for r in reversed(reqs)]

    rpc = JsonRpc(transport)
    out = rpc.batch([("eth_a", []), ("eth_b", []), "eth_c"])
    assert out == ["eth_a", "eth_b", "eth_c"]


def test_batch_raises_on_member_error():
    def transport(reqs):
        resp = []
        for r in reqs:
            if r["method"] == "bad":
                resp.append({"jsonrpc": "2.0", "id": r["id"],
                             "error": {"code": 1, "message": "boom"}})
            else:
                resp.append({"jsonrpc": "2.0", "id": r["id"], "result": "ok"})
        return resp

    rpc = JsonRpc(transport)
    with pytest.raises(JsonRpcError):
        rpc.batch(["good", "bad"])


def test_id_mismatch_detected():
    def transport(req):
        return {"jsonrpc": "2.0", "id": 999, "result": "x"}

    with pytest.raises(ValueError):
        JsonRpc(transport).call("m")
