# コード分析レポート - Re-Name アプリ
作成日: 2026-04-06  
分析対象: `c:\App_Code_Python\re-name\` 全ファイル（実コード分析）

---

## 1. プロジェクト概要

| 項目 | 内容 |
|------|------|
| アプリ名 | Re-Name - ファイルリネームアシスタント |
| 言語 | Python 3.x |
| GUIフレームワーク | PyQt6 |
| アーキテクチャ | オブジェクト指向、MVC的分離（core/ui） |
| 総ファイル数 | 13ファイル（Python×11, QSS×1, JSON×1） |

---

## 2. アーキテクチャ分析

### レイヤー構造
```
┌─────────────────────────────────────────┐
│  UI Layer (ui/)                         │
│  MainWindow → FileListPanel + RenamePanel│
│             → LogPanel + PreviewDialog  │
├─────────────────────────────────────────┤
│  Core Layer (core/)                     │
│  FileManager + RenameOperations + History│
│  ConfigManager                          │
└─────────────────────────────────────────┘
```

### 依存関係
```
main.py
  └── ConfigManager (config_manager.py)
  └── MainWindow (main_window.py)
        ├── FileManager (file_manager.py)
        ├── RenameHistory (rename_history.py)
        ├── FileListPanel → ThumbnailLoader
        ├── RenamePanel → RenameOperation派生クラス
        ├── LogPanel
        └── PreviewDialog
```

---

## 3. クラス別詳細分析

### core層

#### `ConfigManager` (core/config_manager.py)
- **責務**: 設定の永続化（JSON読み書き）
- **設計パターン**: シングルトン的使用（mainで1インスタンスのみ生成）
- **メソッド数**: 5（load, save, get, set, set_many, get_all）
- **設定項目数**: 20項目（ウィンドウ・表示・フィルター・操作設定）
- **強み**: デフォルト値とマージするため後から設定を追加しやすい

#### `FileInfo` (core/file_manager.py)
- **責務**: ファイル1件の情報保持（データクラス）
- **フィールド数**: 7（path, name, extension, size, modified_time, is_image, is_checked）
- **注目**: `is_checked`フィールドで UIのチェック状態とデータを同期している

#### `FileManager` (core/file_manager.py)
- **責務**: フォルダスキャン・フィルタ・ソート・リネーム実行
- **設計上の注意**: リネーム後、`FileInfo`オブジェクトをその場で更新するため参照を保持するUIが自動更新される
- **ソート**: 4種類（name/ext/size/date）×昇順降順 = 8パターン
- **安全チェック**: Windowsで使えない文字(`\/:*?"<>|`)をリネーム前に検出

#### `RenameOperation`派生クラス (core/rename_operations.py)
- **設計パターン**: Template Method（基底クラスで`_check_conflicts`を提供）
- **`PrefixSuffixOperation`**: プレフィックス・サフィックスを`stem`に追加
- **`SequentialOperation`**: `zfill()`でゼロ埋め連番。固定名モードと元名モードを選択可
- **`ReplaceOperation`**: `re.escape()`で通常文字列も正規表現安全に処理

#### `RenameHistory` (core/rename_history.py)
- **設計パターン**: スタック（LIFO）
- **上限**: 100件（超えると最古を削除）
- **Undo処理**: ファイルが存在するか・戻り先が空きかを確認してから実行

### ui層

#### `ThumbnailLoader` (ui/file_list_panel.py)
- **設計**: QThread継承によるバックグラウンド非同期処理
- **シグナル**: `thumbnail_ready(row, QPixmap)`でUIスレッドに安全に描画を委譲
- **停止処理**: `_running`フラグで安全に中断可能

#### `FileListPanel` (ui/file_list_panel.py)
- **列構成**: チェック/サムネイル/ファイル名/拡張子/サイズ の5列
- **サムネイル表示時**: 行高さをサムネイルサイズ+4pxに自動調整
- **チェック状態**: `FileInfo.is_checked`と常に同期（双方向）

#### `RenamePanel` (ui/rename_panel.py)
- **シグナル設計**: 実行はMainWindowに委譲（疎結合）
- **一括操作対象**: チェック済みありならチェック済みのみ、なければ全ファイル
- **設定保存対応**: `get_batch_settings()`と`load_settings()`で起動時復元可能

#### `MainWindow` (ui/main_window.py)
- **応答時間計測**: `time.perf_counter()`で高精度計測（ミリ秒単位）
- **設定保存タイミング**: `closeEvent()`で終了時に自動保存
- **Undo状態管理**: 履歴がある場合のみUndoアクションを有効化

---

## 4. 設計品質評価

| 評価項目 | 評価 | コメント |
|--------|------|--------|
| 単一責任の原則 | ✅高 | core/uiで明確に分離 |
| 開放閉鎖の原則 | ✅高 | RenameOperationを継承して新しい操作を追加可能 |
| 依存性の低さ | ✅高 | uiはcoreに依存するが逆は不可 |
| 設定の永続化 | ✅完全 | 全変数をconfig.jsonで管理 |
| スレッド安全性 | ✅適切 | サムネイル読み込みはQThread+シグナルで安全 |
| エラーハンドリング | ✅適切 | ファイル操作時の例外をキャッチ |

---

## 5. 実装済み機能チェックリスト

- [x] フォルダ選択ダイアログ
- [x] ファイル一覧（テーブル形式）
- [x] 拡張子フィルタリング
- [x] 4種ソート + 昇順/降順
- [x] 画像サムネイル（非同期）ON/OFF切替
- [x] チェックボックス選択、全選択/全解除
- [x] 手動リネーム（クリック→入力→Enter）
- [x] プレフィックス/サフィックス一括追加
- [x] 連番付け（多彩な設定オプション）
- [x] 文字列置換（正規表現対応）
- [x] プレビューダイアログ（競合検出）
- [x] Undo（Ctrl+Z、最大100件）
- [x] ログウィンドウ（色分け表示、ON/OFF）
- [x] 応答時間の常時表示（ステータスバー）
- [x] 全設定の永続化・起動時復元
- [x] ダークテーマデザイン

---

## 6. 改善余地・今後の拡張ポイント

- **ドラッグ&ドロップ**: フォルダをウィンドウにドロップして開く機能
- **拡張子の変更**: 現在は拡張子を除いたstemのみ操作対象（拡張子変更も好む場合あり）
- **進捗表示**: 大量一括リネーム時のプログレスバー
- **リネーム済みハイライト**: リネーム完了ファイルを視覚的に区別
- **右クリックメニュー**: ファイルリスト上の右クリックコンテキストメニュー
