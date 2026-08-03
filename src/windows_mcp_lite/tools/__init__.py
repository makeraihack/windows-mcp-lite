from windows_mcp.desktop.service import Desktop

from . import app, click, locate_element, move, peek_window, read_window, screenshot, scroll, shortcut, type_text


def register_all(mcp, desktop: Desktop) -> None:
    read_window.register(mcp, desktop=desktop)
    peek_window.register(mcp, desktop=desktop)
    locate_element.register(mcp, desktop=desktop)
    screenshot.register(mcp, desktop=desktop)
    click.register(mcp, desktop=desktop)
    type_text.register(mcp, desktop=desktop)
    scroll.register(mcp, desktop=desktop)
    move.register(mcp, desktop=desktop)
    shortcut.register(mcp, desktop=desktop)
    app.register(mcp, desktop=desktop)
