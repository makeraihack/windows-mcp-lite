from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop

from windows_mcp_lite.format import render_compact_tree
from windows_mcp_lite.scope import WindowNotFoundError, capture_window_tree, find_window


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="ReadWindow",
        description=(
            "対象ウィンドウ(既定: 現在アクティブなウィンドウ)のUI要素を軽量なテキストで返す。"
            "windows-mcpのSnapshotと異なり、タスクバーや背景の他ウィンドウの情報は含めない"
            "(実測で約54%軽量)。window_nameでウィンドウタイトルの部分一致検索もできる。"
            "座標が必要な場合はinclude_coords=Trueを指定するか、LocateElementを使う。"
            "クリック・入力等の操作はこのツールでは行わない(windows-mcpを使う)。"
        ),
        annotations=ToolAnnotations(
            title="ReadWindow",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        # windows-mcpのVirtualDesktopManagerがCOMオブジェクトをスレッドローカルに
        # キャッシュしており、fastmcpの既定(run_in_thread=True)だとツール呼び出し毎に
        # 別スレッドへディスパッチされるため、新規ウィンドウの検出が不安定になることを
        # 実機で確認した。全ツールで単一スレッド実行に固定して回避する。
        run_in_thread=False,
    )
    def read_window(window_name: str | None = None, include_coords: bool = False) -> str:
        try:
            window = find_window(desktop, window_name)
        except WindowNotFoundError as err:
            return str(err)

        tree_state = capture_window_tree(desktop, window)
        body = render_compact_tree(tree_state.semantic_tree_root, include_coords=include_coords)

        header = f'window: "{window.name}"'
        if tree_state.truncated:
            header += f"\n(要素数が上限{tree_state.element_limit}に達したため一部省略されています)"
        return f"{header}\n{body}"
