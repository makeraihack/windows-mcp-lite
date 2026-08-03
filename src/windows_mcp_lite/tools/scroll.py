from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop

from windows_mcp_lite.loc import as_loc


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="Scroll",
        description=(
            "座標[x, y]（省略時は現在のマウス位置）でスクロールする。type: vertical(既定)/"
            "horizontal。direction: up/down/left/right。wheel_timesでスクロール量を調整"
            "（1ホイール ≈ 3〜5行）。"
        ),
        annotations=ToolAnnotations(
            title="Scroll",
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        run_in_thread=False,  # 理由はread_window.py参照(スレッドローカルCOM state対策)
    )
    def scroll(
        loc: list[int] | str | None = None,
        type: Literal["horizontal", "vertical"] = "vertical",
        direction: Literal["up", "down", "left", "right"] = "down",
        wheel_times: int = 1,
    ) -> str:
        loc = as_loc(loc)
        if loc is not None and len(loc) != 2:
            raise ValueError("loc must be a list of exactly 2 integers [x, y]")
        response = desktop.scroll(loc, type, direction, wheel_times)
        if response:
            return response
        if loc:
            return f"Scrolled {type} {direction} by {wheel_times} wheel times at ({loc[0]},{loc[1]})."
        return f"Scrolled {type} {direction} by {wheel_times} wheel times."
