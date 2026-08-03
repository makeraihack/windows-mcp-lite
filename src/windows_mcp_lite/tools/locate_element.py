from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop
from windows_mcp.tree.views import SemanticNode

from windows_mcp_lite.scope import WindowNotFoundError, capture_window_tree, find_window


def _collect_matches(node: SemanticNode | None, needle: str, out: list[str]) -> None:
    if node is None:
        return
    if node.element_type in ("interactive", "scrollable") and needle in (node.name or "").lower():
        coords = node.center.to_string() if node.center else "(?)"
        out.append(f'{coords} {node.control_type.lower()} "{node.name}"')
    for child in node.children:
        _collect_matches(child, needle, out)


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="LocateElement",
        description=(
            "対象ウィンドウ内でラベル/テキストが部分一致する要素を検索し、クリック用の座標だけを"
            "返す。ReadWindowのようなウィンドウ全体の一覧は返さないため、クリック先の座標だけ"
            "知りたい時に軽量。"
        ),
        annotations=ToolAnnotations(
            title="LocateElement",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        run_in_thread=False,  # 理由はread_window.py参照(スレッドローカルCOM state対策)
    )
    def locate_element(label: str, window_name: str | None = None) -> str:
        try:
            window = find_window(desktop, window_name)
        except WindowNotFoundError as err:
            return str(err)

        tree_state = capture_window_tree(desktop, window)
        matches: list[str] = []
        _collect_matches(tree_state.semantic_tree_root, label.lower(), matches)

        if not matches:
            return f'"{label}" に一致する要素が見つかりませんでした（window: "{window.name}"）'
        return "\n".join(matches)
