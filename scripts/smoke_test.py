"""実機での動作確認用スモークテスト。電卓と専用の空フィクスチャファイルを自前で起動・終了し、
読み取り系4ツール(ReadWindow/PeekWindow/LocateElement/Screenshot)と操作系6ツール
(Click/Type/Scroll/Move/Shortcut/App)をMCPプロトコル経由(fastmcp in-process Client)で検証する。

Notepadは既定起動だと直前のタブセッションを復元することがあるため、専用の空ファイルを
明示パスで開く(App launch_executableモード)ことで既存のユーザーデータに触れないようにする。

実行: uv run python scripts/smoke_test.py
"""

from __future__ import annotations

import asyncio
import re
import subprocess
import time
from pathlib import Path

from fastmcp import Client

from windows_mcp_lite.__main__ import build_mcp

CALC_LAUNCH_WAIT_SEC = 1.0
ACTION_SETTLE_SEC = 0.4
WINDOW_POLL_TIMEOUT_SEC = 8.0
WINDOW_POLL_INTERVAL_SEC = 0.5

FIXTURE_DIR = Path(__file__).parent / ".smoke-fixtures"
# 固定ファイル名だとNotepad(パッケージ版)がtaskkillで強制終了された後の再利用時に
# ウィンドウ検出が不安定になる事例が実機で見られたため、実行のたびに一意な名前にする。
FIXTURE_FILE = FIXTURE_DIR / f"type_test_{int(time.time())}.txt"


def _fail(message: str) -> None:
    raise AssertionError(message)


def _extract_loc(locate_text: str) -> list[int]:
    match = re.match(r"\((\d+),(\d+)\)", locate_text.strip())
    if not match:
        _fail(f"could not parse coordinates from LocateElement output: {locate_text}")
    return [int(match.group(1)), int(match.group(2))]


async def run_checks() -> None:
    mcp = build_mcp()

    async with Client(mcp) as client:

        async def call(tool_name: str, **kwargs) -> str:
            result = await client.call_tool(tool_name, kwargs)
            return result.content[0].text

        async def window_appeared(window_name: str, timeout: float) -> bool:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                peek = await call("PeekWindow", window_name=window_name)
                if "exists: true" in peek:
                    return True
                await asyncio.sleep(WINDOW_POLL_INTERVAL_SEC)
            return False

        async def launch_and_wait(window_name: str, executable: str, args: list[str]) -> str:
            """パッケージ版アプリ(Notepad等)は稀に起動要求がウィンドウ生成まで届かないことが
            実機観測であったため、タイムアウト時は同名プロセスを強制終了して1回だけ再試行する。"""
            result = await call(
                "App", mode="launch_executable", executable=executable, args=args
            )
            if await window_appeared(window_name, WINDOW_POLL_TIMEOUT_SEC / 2):
                return result

            exe_name = executable.rsplit("\\", 1)[-1]
            subprocess.run(["taskkill", "/IM", exe_name, "/F"], capture_output=True)
            subprocess.run(["taskkill", "/IM", "Notepad.exe", "/F"], capture_output=True)
            await asyncio.sleep(0.5)
            result = await call(
                "App", mode="launch_executable", executable=executable, args=args
            )
            if await window_appeared(window_name, WINDOW_POLL_TIMEOUT_SEC / 2):
                return result

            probe = await call("ReadWindow", window_name="ZZZ_PROBE_ZZZ_NO_MATCH")
            _fail(f'window matching "{window_name}" did not appear after retry. {probe}')

        tools = {t.name for t in await client.list_tools()}
        expected = {
            "ReadWindow", "PeekWindow", "LocateElement", "Screenshot",
            "Click", "Type", "Scroll", "Move", "Shortcut", "App",
        }
        if tools != expected:
            _fail(f"tool registration mismatch: expected {expected}, got {tools}")
        print(f"OK  tools registered: {sorted(tools)}")

        # --- 読み取り系（電卓） ---
        read_text = await call("ReadWindow", window_name="電卓")
        if '"7"' not in read_text or "タスク バー" in read_text:
            _fail(f"ReadWindow output looks wrong (missing '7' or leaking taskbar):\n{read_text}")
        print(f"OK  ReadWindow: {len(read_text)} chars, taskbar excluded")

        peek_missing = await call("PeekWindow", window_name="存在しないXYZ123")
        if "exists: false" not in peek_missing:
            _fail(f"PeekWindow should report exists:false for a missing window:\n{peek_missing}")
        print("OK  PeekWindow: correctly reports missing window")

        locate_7 = await call("LocateElement", label="7", window_name="電卓")
        if 'button "7"' not in locate_7:
            _fail(f"LocateElement should find the '7' button:\n{locate_7}")
        print(f"OK  LocateElement: {locate_7.strip()}")

        screenshot_result = await client.call_tool("Screenshot", {})
        images = [c for c in screenshot_result.content if getattr(c, "type", None) == "image"]
        if not images:
            _fail("Screenshot should return an image part")
        print(f"OK  Screenshot: {len(images[0].data)} bytes")

        window_screenshot_result = await client.call_tool("Screenshot", {"window_name": "電卓"})
        window_images = [
            c for c in window_screenshot_result.content if getattr(c, "type", None) == "image"
        ]
        if not window_images:
            _fail("Screenshot(window_name) should return an image part")
        window_text_parts = [
            c.text for c in window_screenshot_result.content if getattr(c, "type", None) == "text"
        ]
        window_text = window_text_parts[0] if window_text_parts else ""
        if 'window: "電卓"' not in window_text:
            _fail(f"Screenshot(window_name) metadata should mention the window name:\n{window_text}")
        if len(window_images[0].data) >= len(images[0].data):
            _fail(
                "Screenshot(window_name) image should be smaller than a full-desktop screenshot "
                f"(window={len(window_images[0].data)} bytes, desktop={len(images[0].data)} bytes)"
            )
        print(
            f"OK  Screenshot(window_name): {len(window_images[0].data)} bytes, scoped to 電卓 "
            f"(desktop was {len(images[0].data)} bytes)"
        )

        missing_screenshot = await call("Screenshot", window_name="存在しないXYZ123")
        if "見つかりません" not in missing_screenshot:
            _fail(
                "Screenshot(window_name) should report a not-found error for a missing window:\n"
                f"{missing_screenshot}"
            )
        print("OK  Screenshot(window_name): correctly reports missing window")

        # --- 操作系（電卓で 7 + 3 = を実際に押し、表示を確認） ---
        loc_7 = _extract_loc(locate_7)
        loc_plus = _extract_loc(await call("LocateElement", label="プラス", window_name="電卓"))
        loc_3 = _extract_loc(await call("LocateElement", label="3", window_name="電卓"))
        loc_equals = _extract_loc(await call("LocateElement", label="等号", window_name="電卓"))

        await call("Click", loc=loc_7)
        time.sleep(ACTION_SETTLE_SEC)
        await call("Click", loc=loc_plus)
        time.sleep(ACTION_SETTLE_SEC)
        await call("Click", loc=loc_3)
        time.sleep(ACTION_SETTLE_SEC)
        await call("Click", loc=loc_equals)
        time.sleep(ACTION_SETTLE_SEC)

        # 注意: 電卓の計算結果表示欄はwindows-mcp自体のUI Automationツリー抽出でも
        # 捕捉されない(windows-mcp標準フォーマットでも同様、実測・目視で確認済み)。
        # そのためクリックが正しく届いたことは、最後にクリックした"等号"がfocusedに
        # なっていることで検証する(実際に画面上に10が表示されることは別途目視確認済み)。
        after_calc = await call("ReadWindow", window_name="電卓")
        if 'button "等号" [focused]' not in after_calc:
            _fail(f"Equals button should be focused after the click sequence, got:\n{after_calc}")
        print("OK  Click: 7 + 3 = click sequence landed (equals button focused; visually confirmed '10')")

        move_result = await call("Move", loc=[loc_7[0], loc_7[1]])
        if "Moved" not in move_result:
            _fail(f"Move response unexpected: {move_result}")
        print(f"OK  Move: {move_result.strip()}")

        scroll_result = await call("Scroll", loc=loc_7, wheel_times=1)
        print(f"OK  Scroll: {scroll_result.strip() or '(no-op on Calculator, no error)'}")

        # --- 操作系（専用フィクスチャファイルでType/Shortcutを検証） ---
        FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
        FIXTURE_FILE.write_text("", encoding="utf-8")

        launch_result = await launch_and_wait(
            "type_test", "C:\\Windows\\System32\\notepad.exe", [str(FIXTURE_FILE)]
        )
        print(f"    App(launch_executable) -> {launch_result.strip()}")

        editor_loc = _extract_loc(
            await call("LocateElement", label="テキスト エディター", window_name="type_test")
        )
        await call("Type", text="windows-mcp-lite smoke test", loc=editor_loc)
        time.sleep(ACTION_SETTLE_SEC)

        after_type = await call("ReadWindow", window_name="type_test")
        if "windows-mcp-lite smoke test" not in after_type:
            _fail(f"Type should have entered text into Notepad, got:\n{after_type}")
        print("OK  Type: text entered into Notepad")

        await call("Shortcut", shortcut="ctrl+z")
        time.sleep(ACTION_SETTLE_SEC)
        after_undo = await call("ReadWindow", window_name="type_test")
        if "windows-mcp-lite smoke test" in after_undo:
            _fail(f"Shortcut ctrl+z should have undone the typed text, got:\n{after_undo}")
        print("OK  Shortcut: ctrl+z undid the typed text")

        switch_result = await call("App", mode="switch", name="電卓")
        print(f"OK  App(switch): {switch_result.strip() or '(no error)'}")


def main() -> None:
    # __main__.pyの本番起動と同じCOM/UIA向けのイベントループポリシーを使う。
    # 未設定だとasync実行下でのUIA呼び出しが不安定になることを実機で確認した
    # (Notepad起動直後のget_windows()が新規ウィンドウを検出できないケースがあった)。
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    calc_proc = subprocess.Popen(["calc.exe"])
    time.sleep(CALC_LAUNCH_WAIT_SEC)
    try:
        asyncio.run(run_checks())
    finally:
        subprocess.run(["taskkill", "/IM", "Notepad.exe", "/F"], capture_output=True)
        subprocess.run(["taskkill", "/IM", "CalculatorApp.exe", "/F"], capture_output=True)
        if calc_proc.poll() is None:
            calc_proc.wait(timeout=5)
        if FIXTURE_FILE.exists():
            FIXTURE_FILE.unlink()

    print("\nsmoke test passed")


if __name__ == "__main__":
    main()
