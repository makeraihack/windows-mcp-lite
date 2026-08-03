"""windows-mcp標準のツリー表示を圧縮した軽量フォーマッタ。

実測(電卓アプリ、33要素)で標準フォーマットが約2000文字だった内訳を分解すると、
罫線・絶対座標・「[action: click]」という定型サフィックス（ほぼ全要素で同一文言）が
大半を占めていた。このフォーマッタは既定でそれらを省く。
- ツリー罫線（├──等）→ インデントのみ
- action:click（大半の要素の既定動作）→ 省略し、非既定の動作のみ明記
- 座標 → 既定で省略（include_coords=Trueの時のみ付与）
"""

from __future__ import annotations

from windows_mcp.tree.views import SemanticNode

# windows_mcp.tree.views._ACTION_MAPのローカル複製。
# 私的(アンダースコア始まり)ヘルパー関数への依存はDesktop/Tree/SemanticNodeより
# 破壊的変更のリスクが高いと判断し、この小さなマップだけは複製して依存を切り離す。
_ACTION_MAP: dict[str, str] = {
    "edit": "fill",
    "check box": "toggle",
    "checkbox": "toggle",
    "combo box": "select",
    "combobox": "select",
    "slider": "slide",
    "radio button": "select",
    "document": "scroll",
}
_DEFAULT_ACTION = "click"


def _action_for(control_type: str) -> str:
    return _ACTION_MAP.get(control_type.lower(), _DEFAULT_ACTION)


def _meta_suffix(node: SemanticNode) -> str:
    parts: list[str] = []
    if node.element_type in ("interactive", "scrollable"):
        action = _action_for(node.control_type)
        if action != _DEFAULT_ACTION:
            parts.append(f"action:{action}")

    metadata = node.metadata
    if metadata.get("has_focused"):
        parts.append("focused")
    if metadata.get("is_password"):
        parts.append("password")
    value = metadata.get("value")
    if value and value != "(empty)":
        parts.append(f'value:"{value}"')
    toggle = metadata.get("toggle_state")
    if toggle:
        parts.append(f"toggle:{toggle}")
    state = metadata.get("expand_collapse_state")
    if state:
        parts.append(f"state:{state}")
    if metadata.get("vertical_scrollable"):
        parts.append(f"v:{metadata.get('vertical_scroll_percent', 0)}%")
    if metadata.get("horizontal_scrollable"):
        parts.append(f"h:{metadata.get('horizontal_scroll_percent', 0)}%")

    if not parts:
        return ""
    return " [" + " ".join(parts) + "]"


def _format_node(node: SemanticNode, include_coords: bool) -> str:
    ctrl = node.control_type.lower()
    label = f'{ctrl} "{node.name}"' if node.name else ctrl
    coords = f"{node.center.to_string()} " if include_coords and node.center else ""
    return f"{coords}{label}{_meta_suffix(node)}"


def render_compact_tree(root: SemanticNode | None, *, include_coords: bool = False) -> str:
    """圧縮フォーマットでツリーをテキスト化する（罫線なし・インデントのみ）。"""
    if root is None:
        return "(要素なし)"

    lines: list[str] = []

    def walk(node: SemanticNode, depth: int) -> None:
        # ルートは常にwindows-mcp側が挿入する合成"desktop"ノードなので行を出さずスキップする
        if node.element_type != "desktop":
            lines.append("  " * depth + _format_node(node, include_coords))
            depth += 1
        for child in node.children:
            walk(child, depth)

    walk(root, 0)
    return "\n".join(lines) if lines else "(要素なし)"
