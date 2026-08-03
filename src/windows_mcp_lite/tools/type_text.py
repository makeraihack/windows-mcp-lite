from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop

from windows_mcp_lite.loc import as_loc


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="Type",
        description=(
            "座標[x, y]の位置にテキストを入力する。clear=Trueで既存テキストを消してから入力、"
            "press_enter=Trueで入力後にEnterを送る。caret_position: start/idle(既定)/end。"
        ),
        annotations=ToolAnnotations(
            title="Type",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
        run_in_thread=False,  # 理由はread_window.py参照(スレッドローカルCOM state対策)
    )
    def type_text(
        text: str,
        loc: list[int] | str,
        clear: bool = False,
        caret_position: Literal["start", "idle", "end"] = "idle",
        press_enter: bool = False,
    ) -> str:
        loc = as_loc(loc)
        if len(loc) != 2:
            raise ValueError("loc must be a list of exactly 2 integers [x, y]")
        x, y = loc[0], loc[1]
        desktop.type(
            loc=loc,
            text=text,
            caret_position=caret_position,
            clear=clear,
            press_enter=press_enter,
        )
        return f"Typed {text!r} at ({x},{y})."
