"""対象ウィンドウ単位でUIツリーを取得する。

windows-mcpのDesktop.get_state()は常にタスクバー・他の全ウィンドウも含めて走査するため、
その分だけ応答が重くなる（実測: 電卓アプリで54%減）。この課題を回避するため、
Desktop.tree.get_state()を直接、対象ウィンドウのハンドルのみで呼び出し、
他ウィンドウ・タスクバーの走査自体を行わない。
"""

from __future__ import annotations

from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Window
from windows_mcp.tree.views import TreeState


class WindowNotFoundError(Exception):
    pass


def find_window(desktop: Desktop, window_name: str | None) -> Window:
    """window_nameにタイトルが部分一致する最初のウィンドウを返す。Noneならアクティブウィンドウ。"""
    controls_handles = desktop.get_controls_handles()
    windows, _windows_handles = desktop.get_windows(controls_handles=controls_handles)

    if window_name:
        needle = window_name.lower()
        for window in windows:
            if needle in (window.name or "").lower():
                return window
        # モーダルダイアログ表示中のウィンドウはCanMaximize=Falseとなり、windows-mcp本体の
        # get_windows()の「CanMinimizeかつCanMaximizeのみ通す」フィルタで列挙から落ちる。
        # 本体のSnapshotはget_active_window()のフォアグラウンド・フォールバックで同じ状況を
        # 救済しているため、liteの名前検索でも同じ経路で救済する(2026-08-04に実測で原因特定)。
        active = desktop.get_active_window(windows=windows)
        if active is not None and needle in (active.name or "").lower():
            return active
        open_titles = ", ".join(w.name for w in windows if w.name) or "(なし)"
        raise WindowNotFoundError(
            f'"{window_name}" に一致するウィンドウが見つかりません。開いているウィンドウ: {open_titles}'
        )

    active = desktop.get_active_window(windows=windows)
    if active is None:
        raise WindowNotFoundError("アクティブウィンドウを取得できませんでした。")
    return active


def capture_window_tree(desktop: Desktop, window: Window, *, use_dom: bool = False) -> TreeState:
    """対象ウィンドウのみをスコープにしたUIツリーを取得する（タスクバー・他ウィンドウの走査を行わない）。"""
    return desktop.tree.get_state(window.handle, [], use_dom=use_dom)
