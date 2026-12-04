#!/usr/bin/env python3
"""Unit tests for the due-diligence agent's pure logic (no network).

Run: python3 tests/test_agent.py
The holder-concentration test uses a clearly-labelled synthetic fixture to
exercise the percentage math and memo rendering, because public Solana RPC
endpoints rate-limit getTokenLargestAccounts; live runs populate the same
code path from real RPC responses.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import agent  # noqa: E402


def test_price_stats():
    prices = [[1700000000000 + i * 3600000, 100.0 + i] for i in range(50)]
    s = agent.price_stats(prices)
    assert s["first"] == 100.0 and s["last"] == 149.0
    assert abs(s["change_pct"] - 49.0) < 1e-9
    assert s["min"] == 100.0 and s["max"] == 149.0
    assert s["annualised_volatility_pct"] is not None
    print("test_price_stats OK")


def test_address_detection():
    assert agent.looks_like_solana_address("DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263")
    assert not agent.looks_like_solana_address("BONK")
    assert not agent.looks_like_solana_address("0x1234")
    print("test_address_detection OK")


def test_concentration_rendering():
    # Synthetic fixture (test-only): supply 1000, top accounts 400/100/50.
    total = 1000.0
    accounts = [{"address": f"Acct{i}", "ui_amount": v,
                 "pct_of_supply": v / total * 100}
                for i, v in enumerate([400.0, 100.0, 50.0])]
    report = {
        "query": "TEST", "generated_at": "2026-12-04T00:00:00Z", "days": 30,
        "resolution": "fixture", "coin_id": "test", "mint": "MintFixture",
        "categories": [], "flags": [("HIGH", "fixture flag")],
        "sections": {
            "market": {"name": "Test", "symbol": "test", "current_price": 1.0},
            "price_history": {},
            "solana_onchain": {"mint_authority": "AuthFixture", "freeze_authority": None,
                               "decimals": 6, "is_initialized": True,
                               "owner_program": "Tokenkeg", "supply_ui": total,
                               "largest_accounts": accounts,
                               "top1_pct": 40.0, "top5_pct": 55.0, "top10_pct": 55.0},
            "dex_liquidity": {}, "peers": {"basis": "fixture", "rows": []},
        },
        "sources": [],
    }
    memo = agent.render_memo(report)
    assert "top 1 = 40.00%" in memo and "top 10 = 55.00%" in memo
    assert "Acct0" in memo and "Mint authority: AuthFixture" in memo
    print("test_concentration_rendering OK")


if __name__ == "__main__":
    test_price_stats()
    test_address_detection()
    test_concentration_rendering()
    print("all tests passed")
