from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop
from windows_mcp.tools._snapshot_helpers import _as_bool, build_snapshot_response, capture_desktop_state


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="Screenshot",
        description=(
            "デスクトップのスクリーンショットを撮る。windows-mcpのScreenshotと同等(UIツリー抽出なし、"
            "画像のみ)。画像そのものが必要な時に使う。状態確認だけならReadWindow/PeekWindowの方が軽量。"
        ),
        annotations=ToolAnnotations(
            title="Screenshot",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        run_in_thread=False,  # 理由はread_window.py参照(スレッドローカルCOM state対策)
    )
    def screenshot(use_annotation: bool | str = False, display: list[int] | None = None):
        capture_result = capture_desktop_state(
            desktop,
            use_vision=True,
            use_dom=False,
            use_annotation=_as_bool(use_annotation),
            use_ui_tree=False,
            width_reference_line=None,
            height_reference_line=None,
            display=display,
            tool_name="windows-mcp-lite Screenshot tool",
        )
        return build_snapshot_response(
            capture_result,
            include_ui_details=False,
            ui_detail_note="UI Tree: not captured by this tool.",
        )
