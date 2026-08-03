import asyncio

from fastmcp import FastMCP
from windows_mcp.desktop.service import Desktop

from windows_mcp_lite.tools import register_all

INSTRUCTIONS = (
    "windows-mcp-lite provides token-light, read-only tools for inspecting Windows desktop "
    "state (ReadWindow / PeekWindow / LocateElement / Screenshot). Unlike windows-mcp's "
    "Snapshot, ReadWindow/PeekWindow/LocateElement scope to a single window by default and "
    "skip the taskbar and other background windows, and use a compact text format instead of "
    "a box-drawn tree. This server has no click/type/scroll tools by design -- use windows-mcp "
    "for those."
)


def build_mcp() -> FastMCP:
    desktop = Desktop()
    mcp = FastMCP(name="windows-mcp-lite", instructions=INSTRUCTIONS)
    register_all(mcp, desktop)
    return mcp


def main() -> None:
    # windows-mcp本体と同様、COM/UIA連携との相性のためSelectorEventLoopを使う
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    build_mcp().run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
