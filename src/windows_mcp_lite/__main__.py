import asyncio

from fastmcp import FastMCP
from windows_mcp.desktop.service import Desktop

from windows_mcp_lite.tools import register_all

INSTRUCTIONS = (
    "windows-mcp-lite is a token-light alternative to windows-mcp for reading and operating "
    "Windows desktop UI: ReadWindow / PeekWindow / LocateElement / Screenshot for observation, "
    "and Click / Type / Scroll / Move / Shortcut / App for interaction. Unlike windows-mcp's "
    "Snapshot, ReadWindow/PeekWindow/LocateElement scope to a single window by default and "
    "skip the taskbar and other background windows, and use a compact text format instead of "
    "a box-drawn tree. Typical flow: ReadWindow or LocateElement to find an element's "
    "coordinates, then Click/Type/Scroll/Move at those coordinates. This server does not track "
    "numeric element labels from a prior Snapshot -- pass explicit [x, y] coordinates to the "
    "interaction tools."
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
