import io

from fastmcp.utilities.types import Image
from mcp.types import ToolAnnotations
from PIL import Image as PILImage
from windows_mcp import uia
from windows_mcp.desktop.service import Desktop
from windows_mcp.tools._snapshot_helpers import (
    MAX_IMAGE_HEIGHT,
    MAX_IMAGE_WIDTH,
    _as_bool,
    _screenshot_scale,
    build_snapshot_response,
    capture_desktop_state,
)

from windows_mcp_lite.scope import WindowNotFoundError, capture_window_tree, find_window


def _capture_window_screenshot(desktop: Desktop, window_name: str, use_annotation: bool) -> list:
    """対象ウィンドウの領域だけを切り出してスクリーンショットを撮る。
    デスクトップ全体を撮る既定動作と異なり、タスクバーや背景の他ウィンドウは写り込まない。
    見つからなければWindowNotFoundError(呼び出し元でキャッチする)。
    """
    window = find_window(desktop, window_name)

    box = window.bounding_box
    capture_rect = uia.Rect(left=box.left, top=box.top, right=box.right, bottom=box.bottom)
    cursor_position = desktop.get_cursor_location()

    if use_annotation:
        tree_state = capture_window_tree(desktop, window)
        screenshot = desktop.get_annotated_screenshot(
            nodes=tree_state.interactive_nodes,
            cursor_pos=cursor_position,
            capture_rect=capture_rect,
        )
    else:
        screenshot = desktop.get_screenshot(capture_rect=capture_rect)

    original_width, original_height = screenshot.width, screenshot.height
    scale = _screenshot_scale()
    if original_width > MAX_IMAGE_WIDTH:
        scale = min(scale, MAX_IMAGE_WIDTH / original_width)
    if original_height > MAX_IMAGE_HEIGHT:
        scale = min(scale, MAX_IMAGE_HEIGHT / original_height)
    if scale != 1.0:
        screenshot = screenshot.resize(
            (max(1, int(original_width * scale)), max(1, int(original_height * scale))),
            PILImage.LANCZOS,
        )

    buffered = io.BytesIO()
    screenshot.save(buffered, format="PNG")
    screenshot_bytes = buffered.getvalue()
    buffered.close()

    metadata = f'window: "{window.name}"\n'
    if scale != 1.0:
        coord_scale = round(1.0 / scale, 6)
        metadata += (
            f"Screenshot Original Size: {original_width}x{original_height}\n"
            f"Screenshot Coordinate Scale: {coord_scale} "
            f"— image pixels are downscaled; multiply every image pixel coordinate by "
            f"{coord_scale} before passing to Click, Move, Scroll, or any loc= argument\n"
        )
    else:
        metadata += f"Screenshot Size: {original_width}x{original_height}\n"
    metadata += f"Cursor Position: {cursor_position}\n"
    backend = getattr(desktop, "_last_screenshot_backend", None)
    if backend:
        metadata += f"Screenshot Backend: {backend}\n"
    metadata += "UI Tree: not captured by this tool.\n"

    return [metadata, Image(data=screenshot_bytes, format="png")]


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="Screenshot",
        description=(
            "デスクトップのスクリーンショットを撮る。windows-mcpのScreenshotと同等(UIツリー抽出なし、"
            "画像のみ)。画像そのものが必要な時に使う。状態確認だけならReadWindow/PeekWindowの方が軽量。"
            "window_nameを指定すると、そのウィンドウの領域だけを切り出す(タスクバーや背景の他ウィンドウ、"
            "無関係な情報は写り込まない)。特定のウィンドウの見た目を確認したいだけならこちらを使う。"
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
    def screenshot(
        use_annotation: bool | str = False,
        display: list[int] | None = None,
        window_name: str | None = None,
    ):
        if window_name:
            try:
                return _capture_window_screenshot(desktop, window_name, _as_bool(use_annotation))
            except WindowNotFoundError as err:
                return str(err)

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
