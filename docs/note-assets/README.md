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
3. **確認ダイアログ表示中のウィンドウが名前検索で検出できないバグに遭遇→根本原因を特定して修正済み（2026-08-04）**。モーダルダイアログ表示中のウィンドウは`CanMaximize=False`になり、windows-mcp本体の`get_windows()`の「最小化・最大化が両方可能なウィンドウのみ通す」フィルタで列挙から落ちる。本体のSnapshotは「フォアグラウンドなら列挙外でも直接拾う」フォールバックで偶然見えていただけだった。liteにも同じフォールバックを追加して解決（回帰テストで修正前FAIL→修正後PASSを確認）。最初はスレッドローカルCOMを疑ったが外れで、真因はコードパスの違いだった——という調査過程自体が記事の「ハマったポイント」に使える（詳細はPLAN.mdの「既知の制約」参照）。
