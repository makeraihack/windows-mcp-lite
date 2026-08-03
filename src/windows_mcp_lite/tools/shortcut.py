from mcp.types import ToolAnnotations
from windows_mcp.desktop.service import Desktop


def register(mcp, *, desktop: Desktop) -> None:
    @mcp.tool(
        name="Shortcut",
        description=(
            "「+」区切りのキー組み合わせでキーボードショートカットを実行する。"
            '例: "ctrl+c"(コピー), "ctrl+v"(貼り付け), "alt+tab"(アプリ切替), '
            '"win+r"(ファイル名を指定して実行)。'
        ),
        annotations=ToolAnnotations(
            title="Shortcut",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    def shortcut(shortcut: str) -> str:
        desktop.shortcut(shortcut)
        return f"Pressed {shortcut}."
