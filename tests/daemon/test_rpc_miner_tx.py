from __future__ import annotations

import json
import logging

from pathlib import Path
from typing import Any

import pytest
from monero import MoneroBlock, MoneroDaemonRpc

from utils import BaseTestClass, FakeRawRpcServer

logger: logging.Logger = logging.getLogger("TestMoneroDaemonRpcMinerTx")

# the responses of the `get_block` method of a regtest daemon, for its genesis block (its miner tx is version 1) and its block 1 (version 2),
# and the hex of their miner txs that the same daemon gives for each tx by hash
RESPONSES: dict[str, dict[str, Any]] = json.loads((Path(__file__).parent / "get_block_responses.json").read_text())

# the hash of the prunable part of a miner tx of version 2, which has none: the one of an empty string
EMPTY_PRUNABLE_HASH: str = "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"


def _get_block(name: str) -> MoneroBlock:
    """The block that a client reads from the response of `get_block` that a daemon gives for the block `name`."""
    with FakeRawRpcServer() as server:
        server.set_response("/json_rpc", {"jsonrpc": "2.0", "id": "0", "result": RESPONSES[name]["result"]})
        return MoneroDaemonRpc(server.uri).get_block_by_height(0)


@pytest.mark.unit
class TestMoneroDaemonRpcMinerTx(BaseTestClass):
    """Miner tx of the blocks that a daemon gives in JSON unit tests."""

    #region Tests

    # The miner tx of a block has its hash, the hex of its blob and the hash of its prunable part, which the JSON of the block does not have
    def test_miner_tx_of_a_v2_block(self) -> None:
        block: MoneroBlock = _get_block("v2")
        miner_tx = block.miner_tx
        assert miner_tx is not None
        assert miner_tx.hash == RESPONSES["v2"]["result"]["miner_tx_hash"]
        assert miner_tx.is_miner_tx is True
        assert miner_tx.full_hex == RESPONSES["v2"]["miner_tx_hex"]
        assert miner_tx.prunable_hash == EMPTY_PRUNABLE_HASH
        assert miner_tx.fee == 0
        assert miner_tx.in_tx_pool is False
        assert miner_tx.is_double_spend_seen is False

    # A miner tx of version 1 has the hex, but no prunable part to hash
    def test_miner_tx_of_a_v1_block(self) -> None:
        block: MoneroBlock = _get_block("genesis")
        miner_tx = block.miner_tx
        assert miner_tx is not None
        assert miner_tx.hash == RESPONSES["genesis"]["result"]["miner_tx_hash"]
        assert miner_tx.full_hex == RESPONSES["genesis"]["miner_tx_hex"]
        assert miner_tx.prunable_hash is None
        assert miner_tx.fee == 0

    # A blob of the block that is not one leaves the miner tx as the JSON gives it, instead of raising an error
    def test_miner_tx_of_a_block_with_a_blob_that_is_not_valid(self) -> None:
        result: dict[str, Any] = dict(RESPONSES["v2"]["result"])
        result["blob"] = "00" * 10
        with FakeRawRpcServer() as server:
            server.set_response("/json_rpc", {"jsonrpc": "2.0", "id": "0", "result": result})
            block: MoneroBlock = MoneroDaemonRpc(server.uri).get_block_by_height(0)
        assert block.miner_tx is not None
        assert block.miner_tx.hash == result["miner_tx_hash"]
        assert block.miner_tx.full_hex is None
        assert block.miner_tx.prunable_hash is None

    #endregion
