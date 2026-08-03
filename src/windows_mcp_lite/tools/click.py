from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop

from windows_mcp_lite.loc import as_loc


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="Click",
        description=(
            "座標[x, y]でマウスクリックを行う。button: left(選択/実行)/right(コンテキストメニュー)/"
            "middle。clicks: 0=ホバーのみ、1=シングルクリック、2=ダブルクリック。"
            "座標はLocateElementで取得できる。"
        ),
        annotations=ToolAnnotations(
            title="Click",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
        run_in_thread=False,  # 理由はread_window.py参照(スレッドローカルCOM state対策)
    )
    def click(
        loc: list[int] | str,
        button: Literal["left", "right", "middle"] = "left",
        clicks: int = 1,
    ) -> str:
        loc = as_loc(loc)
        if len(loc) != 2:
            raise ValueError("loc must be a list of exactly 2 integers [x, y]")
        x, y = loc[0], loc[1]
        desktop.click(loc=loc, button=button, clicks=clicks)
        label = {0: "Hover", 1: "Single", 2: "Double"}.get(clicks, str(clicks))
        return f"{label} {button} clicked at ({x},{y})."
