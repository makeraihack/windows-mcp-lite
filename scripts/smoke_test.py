"""実機での動作確認用スモークテスト。電卓を自前で起動・終了し、全4ツールをMCPプロトコル
経由で実行して応答を検証する（fastmcpのin-process Clientを使い、stdioは経由しない）。

実行: uv run python scripts/smoke_test.py
"""

from __future__ import annotations

import asyncio
import subprocess
import time

from fastmcp import Client

from windows_mcp_lite.__main__ import build_mcp

CALC_LAUNCH_WAIT_SEC = 1.0


def _fail(message: str) -> None:
    raise AssertionError(message)


async def run_checks() -> None:
    mcp = build_mcp()

    async with Client(mcp) as client:
        tools = {t.name for t in await client.list_tools()}
        expected = {"ReadWindow", "PeekWindow", "LocateElement", "Screenshot"}
        if tools != expected:
            _fail(f"tool registration mismatch: expected {expected}, got {tools}")
        print(f"OK  tools registered: {sorted(tools)}")

        read_result = await client.call_tool("ReadWindow", {"window_name": "電卓"})
        read_text = read_result.content[0].text
        if '"7"' not in read_text or "タスク バー" in read_text:
            _fail(f"ReadWindow output looks wrong (missing '7' or leaking taskbar):\n{read_text}")
        print(f"OK  ReadWindow: {len(read_text)} chars, taskbar excluded")

        peek_missing = await client.call_tool("PeekWindow", {"window_name": "存在しないXYZ123"})
        if "exists: false" not in peek_missing.content[0].text:
            _fail(f"PeekWindow should report exists:false for a missing window:\n{peek_missing.content[0].text}")
        print("OK  PeekWindow: correctly reports missing window")

        peek_found = await client.call_tool(
            "PeekWindow", {"window_name": "電卓", "contains_text": "メモリ加算"}
        )
        if 'contains_text("メモリ加算"): true' not in peek_found.content[0].text:
            _fail(f"PeekWindow should find 'メモリ加算' in Calculator:\n{peek_found.content[0].text}")
        print("OK  PeekWindow: contains_text match")

        locate_result = await client.call_tool(
            "LocateElement", {"label": "7", "window_name": "電卓"}
        )
        locate_text = locate_result.content[0].text
        if 'button "7"' not in locate_text:
            _fail(f"LocateElement should find the '7' button:\n{locate_text}")
        print(f"OK  LocateElement: {locate_text.strip()}")

        screenshot_result = await client.call_tool("Screenshot", {})
        images = [c for c in screenshot_result.content if getattr(c, "type", None) == "image"]
        if not images:
            _fail("Screenshot should return an image part")
        print(f"OK  Screenshot: {len(images[0].data)} bytes")


def main() -> None:
    proc = subprocess.Popen(["calc.exe"])
    time.sleep(CALC_LAUNCH_WAIT_SEC)
    try:
        asyncio.run(run_checks())
    finally:
        subprocess.run(["taskkill", "/IM", "CalculatorApp.exe", "/F"], capture_output=True)
        proc.wait(timeout=5) if proc.poll() is None else None

    print("\nsmoke test passed")


if __name__ == "__main__":
    main()
