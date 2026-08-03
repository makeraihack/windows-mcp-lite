from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop

from windows_mcp_lite.loc import as_loc


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="Move",
        description=(
            "マウスカーソルを座標[x, y]へ移動する（既定はホバーのみ）。drag=Trueでドラッグ&ドロップ"
            "を行う。from_locを指定すると開始位置を明示できる（省略時は現在のマウス位置から開始）。"
            "durationで移動時間を指定できる。"
        ),
        annotations=ToolAnnotations(
            title="Move",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
        run_in_thread=False,  # 理由はread_window.py参照(スレッドローカルCOM state対策)
    )
    def move(
        loc: list[int] | str,
        drag: bool = False,
        from_loc: list[int] | str | None = None,
        duration: float | None = None,
    ) -> str:
        loc = as_loc(loc)
        from_loc = as_loc(from_loc)
        if not isinstance(loc, list) or len(loc) != 2:
            raise ValueError("loc must be a list of exactly 2 integers [x, y]")
        if from_loc is not None and (not isinstance(from_loc, list) or len(from_loc) != 2):
            raise ValueError("from_loc must be a list of exactly 2 integers [x, y]")
        if (from_loc is not None or duration is not None) and not drag:
            raise ValueError("from_loc and duration require drag=True")

        x, y = loc[0], loc[1]
        if not drag:
            desktop.move(loc)
            return f"Moved the mouse pointer to ({x},{y})."

        result = desktop.drag(loc, from_loc=from_loc, duration=duration)
        start_x, start_y = result["start"]
        effective_duration = result["duration"]
        if effective_duration is None:
            return f"Dragged from ({start_x},{start_y}) to ({x},{y})."
        return f"Dragged from ({start_x},{start_y}) to ({x},{y}) over {effective_duration:.3f} seconds."
