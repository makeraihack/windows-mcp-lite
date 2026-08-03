"""回帰テスト: 確認ダイアログ表示中のウィンドウを名前検索で検出できること。

背景(2026-08-04解明):
存在しないファイルパスでNotepadを開くと「作成しますか」ダイアログが出る。この状態の
ウィンドウは CanMaximize=False となり、windows-mcp本体の get_windows() にある
「CanMinimize かつ CanMaximize のウィンドウのみ通す」フィルタ(service.py:1018)で
本体側でも列挙から除外される。本体の Snapshot で見えていたのは get_active_window() の
「列挙に無くてもフォアグラウンドなら直接 Window 化する」フォールバック経由。
liteの find_window は名前検索時にフィルタ済みリストしか見ていなかったため検出できなかった。

このテストは修正前は FAIL、フォアグラウンド・フォールバック追加後は PASS する。
"""

import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

from fastmcp import Client

from windows_mcp_lite.__main__ import build_mcp

RESULT_PATH = Path(__file__).with_name("regression_dialog_window_result.txt")
POLL_INTERVAL_SECONDS = 1.0
DETECT_TIMEOUT_SECONDS = 15.0


def _kill_notepad() -> None:
    for image in ("Notepad.exe", "notepad.exe"):
        subprocess.run(["taskkill", "/IM", image, "/F"], capture_output=True)


async def run_check() -> bool:
    lines: list[str] = []
    target = Path.home() / f"AppData/Local/Temp/regression_dialog_{int(time.time())}.txt"
    assert not target.exists(), f"前提エラー: {target} が既に存在します"

    mcp = build_mcp()
    ok = False
    try:
        async with Client(mcp) as client:
            # 存在しないファイルを開き「作成しますか」ダイアログを出す
            subprocess.Popen(["notepad.exe", str(target)], shell=False)

            deadline = time.monotonic() + DETECT_TIMEOUT_SECONDS
            while time.monotonic() < deadline:
                result = await client.call_tool(
                    "PeekWindow", {"window_name": "メモ帳"}
                )
                text = result.content[0].text
                lines.append(f"[{time.monotonic():.1f}] PeekWindow: {json.dumps(text, ensure_ascii=False)}")
                if "exists: true" in text:
                    ok = True
                    break
                await asyncio.sleep(POLL_INTERVAL_SECONDS)
    finally:
        _kill_notepad()
        if target.exists():
            target.unlink()

    lines.append(f"RESULT: {'PASS' if ok else 'FAIL'}")
    RESULT_PATH.write_text("\n".join(lines), encoding="utf-8")
    return ok


def main() -> None:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    ok = asyncio.run(run_check())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
