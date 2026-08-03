from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop
from windows_mcp.tree.views import SemanticNode

from windows_mcp_lite.scope import WindowNotFoundError, capture_window_tree, find_window


def _contains_text(node: SemanticNode | None, needle: str) -> bool:
    if node is None:
        return False
    if needle in (node.name or "").lower():
        return True
    return any(_contains_text(child, needle) for child in node.children)


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="PeekWindow",
        description=(
            "ウィンドウの存在確認、または特定のテキストがそのウィンドウ内に表示されているかを"
            "真偽値だけで返す。画像もUIツリー全体も返さないため、状態の有無だけ知りたい時に"
            "ReadWindowより軽量。"
        ),
        annotations=ToolAnnotations(
            title="PeekWindow",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        run_in_thread=False,  # 理由はread_window.py参照(スレッドローカルCOM state対策)
    )
    def peek_window(window_name: str | None = None, contains_text: str | None = None) -> str:
        try:
            window = find_window(desktop, window_name)
        except WindowNotFoundError:
            return "exists: false"

        if not contains_text:
            return f'exists: true\nwindow: "{window.name}"'

        tree_state = capture_window_tree(desktop, window)
        found = _contains_text(tree_state.semantic_tree_root, contains_text.lower())
        return (
            f'exists: true\nwindow: "{window.name}"\n'
            f'contains_text("{contains_text}"): {str(found).lower()}'
        )
