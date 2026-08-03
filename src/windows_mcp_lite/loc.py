"""座標引数の正規化。

一部のMCPクライアントはanyOfスキーマの座標を'[100, 200]'のようなJSON文字列として
渡してくることがある(windows-mcp本体と同じ既知の挙動)。ここで吸収する。
"""

from __future__ import annotations

import json


def as_loc(value: list[int] | str | None) -> list[int] | None:
    if value is None or isinstance(value, list):
        return value
    return json.loads(value)
