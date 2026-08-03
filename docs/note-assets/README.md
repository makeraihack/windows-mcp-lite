# note記事用素材（2026-08-03収集）

本番のClaude Codeセッションで、windows-mcpとwindows-mcp-liteをそれぞれ実際に呼び出して集めた実測値・画像。

## 実測比較（本番サーバー同士、同じ電卓ウィンドウ）

| | 文字数 |
|---|---|
| windows-mcp `Snapshot`（デスクトップ全体） | 5630文字 |
| windows-mcp-lite `ReadWindow`（電卓のみ） | 678文字 |
| **削減率** | **88.0%** |

- `comparison_windows-mcp_snapshot.txt`: windows-mcp本体の生の応答
- `comparison_windows-mcp-lite_readwindow.txt`: windows-mcp-liteの生の応答

## スクリーンショット

- `calculator_7plus3_result.png`: `LocateElement`で座標取得→`Click`を4回実行して「7+3=」を計算させた結果。実際に「10」が表示されている
- `notepad_type_demo.png`: `Type`ツールで日本語テキストを入力した結果

## 実機検証で判明した既知の制約（記事の「ハマったポイント」に使える）

1. **電卓の計算結果表示欄はUI Automationツリーに現れない**（windows-mcp標準でも同様、lite固有の問題ではない）。クリックが効いたことはフォーカス状態の変化とスクリーンショット目視で確認した。
2. **Windows 11パッケージ版Notepadは、同じファイルパスをtaskkill /Fで強制終了した直後に同じパスで再度開くと、ウィンドウ検出が不安定になることがある**。自動テストでは実行毎に一意なファイル名を使うことで回避。
3. **liteサーバーで複数回操作した後、新規ウィンドウ（特に確認ダイアログを伴うもの）の検出が一時的に失敗することが本番セッションでも再現した**。windows-mcp本体（別プロセス）からのクリックでダイアログを閉じたところ解消した。原因はwindows-mcp内部の`VirtualDesktopManager`(COMオブジェクト)が`threading.local()`でスレッドごとにキャッシュされている実装に起因すると推測している（未確定、詳細はPLAN.mdの「既知の制約」参照）。
