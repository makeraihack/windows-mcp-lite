from windows_mcp.desktop.service import Desktop

from . import locate_element, peek_window, read_window, screenshot


def register_all(mcp, desktop: Desktop) -> None:
    read_window.register(mcp, desktop=desktop)
    peek_window.register(mcp, desktop=desktop)
    locate_element.register(mcp, desktop=desktop)
    screenshot.register(mcp, desktop=desktop)
