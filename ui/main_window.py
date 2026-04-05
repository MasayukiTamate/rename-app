"""
メインウィンドウモジュール
役割: アプリケーションのメインウィンドウ。全コンポーネントを統合し、
      リネーム実行・Undo・設定保存・応答時間表示を管理する。
関連クラス: MainWindow（QMainWindow継承）
"""

import time
import os
from pathlib import Path
from typing import List, Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QSplitter,
    QFileDialog, QMessageBox, QLabel, QToolBar, QStatusBar
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence, QShortcut

from core.config_manager import ConfigManager
from core.file_manager import FileManager, FileInfo
from core.rename_history import RenameHistory
from core.rename_operations import RenamePreview

from ui.file_list_panel import FileListPanel
from ui.rename_panel import RenamePanel
from ui.preview_dialog import PreviewDialog
from ui.log_panel import LogPanel


class MainWindow(QMainWindow):
    """
    アプリケーションのメインウィンドウクラス。
    全UIコンポーネントを統合し、以下の責務を持つ:
      - フォルダ選択・ファイル読み込み
      - 手動リネームと一括リネームの実行
      - Undo履歴の管理
      - 設定の保存・復元
      - 応答時間の常時表示
      - ログの記録

    関連変数:
        _config      - 設定管理オブジェクト
        _file_mgr    - ファイル管理オブジェクト
        _history     - Undo履歴オブジェクト
        _file_panel  - ファイルリストパネル
        _rename_panel - リネームパネル
        _log_panel   - ログパネル
        _response_label - 応答時間表示ラベル
    関連関数: _open_folder(), _execute_manual_rename(), _execute_batch_rename(),
              _undo(), _save_settings()
    """

    APP_NAME = "✨ Re-Name - ファイルリネームアシスタント"

    def __init__(self, config: ConfigManager):
        """
        初期化。設定を受け取り、コンポーネントを構築する。

        Args:
            config: ConfigManagerオブジェクト（起動時に読み込み済み）
        関連変数: _config, _file_mgr, _history
        関連関数: _setup_ui(), _connect_signals(), _restore_settings()
        """
        super().__init__()
        self._config = config                  # 設定管理
        self._file_mgr = FileManager()         # ファイル管理
        self._history = RenameHistory()        # Undo履歴

        self.setWindowTitle(self.APP_NAME)
        self._setup_ui()
        self._connect_signals()
        self._restore_settings()

    # ════════════════════════ UI構築 ════════════════════════

    def _setup_ui(self) -> None:
        """
        ウィンドウ全体のUIを構築する。
        ツールバー、スプリッター（ファイルリスト＋リネームパネル）、
        ドック（ログ）、ステータスバーを配置する。

        関連変数: _file_panel, _rename_panel, _log_panel, _response_label, _undo_action
        関連関数: _create_toolbar(), _create_status_bar()
        """
        # ── ツールバー ──
        self._create_toolbar()

        # ── 中央ウィジェット（スプリッター） ──
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(3)

        # 左: ファイルリストパネル
        self._file_panel = FileListPanel(self._file_mgr)
        self._file_panel.setMinimumWidth(320)

        # 右: リネームパネル
        self._rename_panel = RenamePanel()
        self._rename_panel.setMinimumWidth(300)
        self._rename_panel.setMaximumWidth(500)

        splitter.addWidget(self._file_panel)
        splitter.addWidget(self._rename_panel)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        self.setCentralWidget(splitter)

        # ── ログドックウィジェット ──
        self._log_panel = LogPanel(self)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._log_panel)

        # ── ステータスバー ──
        self._create_status_bar()

    def _create_toolbar(self) -> None:
        """
        ツールバーを作成してウィンドウ上部に配置する。
        フォルダ選択・Undo・ログ表示切り替えアクションを追加する。

        関連変数: _undo_action
        """
        toolbar = QToolBar("メインツールバー")
        toolbar.setMovable(False)
        toolbar.setObjectName("mainToolbar")
        self.addToolBar(toolbar)

        # フォルダを開くアクション
        open_action = QAction("📁 フォルダを開く", self)
        open_action.setToolTip("リネーム対象のフォルダを選択する (Ctrl+O)")
        open_action.setShortcut(QKeySequence("Ctrl+O"))
        open_action.triggered.connect(self._open_folder)
        toolbar.addAction(open_action)

        toolbar.addSeparator()

        # Undoアクション
        self._undo_action = QAction("↩ 元に戻す", self)
        self._undo_action.setToolTip("最後のリネームを取り消す (Ctrl+Z)")
        self._undo_action.setShortcut(QKeySequence("Ctrl+Z"))
        self._undo_action.setEnabled(False)
        self._undo_action.triggered.connect(self._undo)
        toolbar.addAction(self._undo_action)

        toolbar.addSeparator()

        # ログ表示切り替えアクション
        log_action = QAction("📋 ログ 表示/非表示", self)
        log_action.setToolTip("ログウィンドウを表示/非表示する (Ctrl+L)")
        log_action.setShortcut(QKeySequence("Ctrl+L"))
        log_action.triggered.connect(self._toggle_log)
        toolbar.addAction(log_action)

        toolbar.addSeparator()

        # フォルダ再読み込みアクション
        reload_action = QAction("🔄 再読み込み", self)
        reload_action.setToolTip("フォルダを再スキャンする (F5)")
        reload_action.setShortcut(QKeySequence("F5"))
        reload_action.triggered.connect(self._reload_folder)
        toolbar.addAction(reload_action)

    def _create_status_bar(self) -> None:
        """
        ステータスバーを作成する。
        フォルダパス表示と応答時間表示ラベルを配置する。

        関連変数: _folder_label, _response_label
        """
        status_bar = self.statusBar()

        # 現在のフォルダパス表示
        self._folder_label = QLabel("フォルダ未選択")
        self._folder_label.setObjectName("folderLabel")
        status_bar.addWidget(self._folder_label, stretch=1)

        # 応答時間の常時表示（右寄せ）
        self._response_label = QLabel("⏱ --")
        self._response_label.setObjectName("responseTimeLabel")
        self._response_label.setToolTip("最後の操作の応答時間")
        status_bar.addPermanentWidget(self._response_label)

    # ════════════════════════ シグナル接続 ════════════════════════

    def _connect_signals(self) -> None:
        """
        各コンポーネント間のシグナル・スロット接続を設定する。

        関連変数: _file_panel, _rename_panel
        """
        # ファイルパネル → リネームパネル（ファイル選択）
        self._file_panel.file_selected.connect(self._on_file_selected)
        # ファイルパネル → リネームパネル（チェック状態変化）
        self._file_panel.selection_changed.connect(self._on_selection_changed)

        # リネームパネル → 手動リネーム実行
        self._rename_panel.manual_rename_requested.connect(self._execute_manual_rename)
        # リネームパネル → 一括プレビュー実行
        self._rename_panel.batch_preview_requested.connect(self._show_batch_preview)

    # ════════════════════════ 設定の保存・復元 ════════════════════════

    def _restore_settings(self) -> None:
        """
        起動時に設定ファイルから設定を復元してUIに反映する。

        関連変数: _config, _file_panel, _rename_panel, _log_panel
        関連関数: _config.get_all()
        """
        settings = self._config.get_all()

        # ウィンドウサイズ・位置
        self.resize(settings.get("window_width", 1280), settings.get("window_height", 800))
        self.move(settings.get("window_x", 100), settings.get("window_y", 100))

        # ファイルリストパネル設定
        self._file_panel.apply_settings(settings)

        # リネームパネル設定
        self._rename_panel.load_settings(settings)

        # ログパネルの表示/非表示
        log_visible = settings.get("log_visible", True)
        self._log_panel.setVisible(log_visible)

        # 前回のフォルダを自動で開く
        last_folder = settings.get("last_folder", "")
        if last_folder and os.path.isdir(last_folder):
            self._load_folder(last_folder)

        self._log_panel.append_log("🌸 アプリケーションを起動しました", "system")

    def _save_settings(self) -> None:
        """
        現在のUI状態を設定ファイルに保存する。
        ウィンドウサイズ・位置、表示設定、一括操作設定を保存する。

        関連変数: _config, _file_panel, _rename_panel, _log_panel
        关联函数: _config.set_many()
        """
        geo = self.geometry()
        updates = {
            "window_width":  geo.width(),
            "window_height": geo.height(),
            "window_x":      geo.x(),
            "window_y":      geo.y(),
            "log_visible":   self._log_panel.isVisible(),
            "last_folder":   str(self._file_mgr.folder_path) if self._file_mgr.folder_path else "",
        }
        updates.update(self._file_panel.get_display_settings())
        updates.update(self._rename_panel.get_batch_settings())
        self._config.set_many(updates)

    # ════════════════════════ フォルダ操作 ════════════════════════

    def _open_folder(self) -> None:
        """
        フォルダ選択ダイアログを開いてフォルダを読み込む。

        関連変数: _config, _file_mgr
        関連関数: _load_folder()
        """
        last = self._config.get("last_folder", "")
        start_dir = last if last and os.path.isdir(last) else ""
        folder = QFileDialog.getExistingDirectory(
            self, "フォルダを選択", start_dir,
            QFileDialog.Option.ShowDirsOnly
        )
        if folder:
            self._load_folder(folder)

    def _load_folder(self, folder_path: str) -> None:
        """
        指定フォルダを読み込んでUIを更新する。
        Undo履歴もリセットする。

        Args:
            folder_path: 読み込むフォルダのパス
        関連変数: _file_panel, _history, _folder_label, _undo_action
        関連関数: _log_panel.append_log()
        """
        t_start = time.perf_counter()

        self._history.clear()
        self._undo_action.setEnabled(False)
        self._file_panel.load_folder(folder_path)

        elapsed_ms = (time.perf_counter() - t_start) * 1000
        self._show_response_time(elapsed_ms)

        folder_name = Path(folder_path).name
        self._folder_label.setText(f"📁 {folder_path}")
        count = self._file_mgr.get_file_count()
        self._log_panel.append_log(
            f"🌟 フォルダを開きました: {folder_name}  ({count} 件)", "system"
        )
        self.setWindowTitle(f"{self.APP_NAME}  —  {folder_name}")

    def _reload_folder(self) -> None:
        """
        現在のフォルダを再読み込みする。

        関連変数: _file_mgr, _file_panel
        関連関数: _load_folder()
        """
        if self._file_mgr.folder_path:
            self._load_folder(str(self._file_mgr.folder_path))
            self._log_panel.append_log("🔄 フォルダを再読み込みしました", "system")

    # ════════════════════════ リネーム実行 ════════════════════════

    def _on_file_selected(self, file_info: FileInfo) -> None:
        """
        ファイルリストでファイルが選択された時の処理。
        リネームパネルに選択ファイルを設定する。

        Args:
            file_info: 選択されたFileInfo
        関連変数: _rename_panel
        """
        self._rename_panel.set_selected_file(file_info)

    def _on_selection_changed(self) -> None:
        """
        チェックボックスの状態が変化した時の処理。
        リネームパネルの一括操作対象ファイルリストを更新する。

        関連変数: _file_panel, _rename_panel
        """
        checked = self._file_panel.get_checked_files()
        # チェックなしの場合は全ファイルを対象にする
        targets = checked if checked else self._file_panel.get_all_files()
        self._rename_panel.set_target_files(targets)

    def _execute_manual_rename(self, file_info: FileInfo, new_name: str) -> None:
        """
        手動リネームを実行する。
        成功時はUndo履歴に記録し、ファイルリストを更新する。

        Args:
            file_info: リネーム対象のFileInfo
            new_name:  新しいファイル名
        関連変数: _file_mgr, _history, _undo_action, _file_panel, _rename_panel
        関連関数: _log_panel.append_log(), _show_response_time()
        """
        t_start = time.perf_counter()
        old_name = file_info.name
        old_path = file_info.path

        success, error_msg = self._file_mgr.rename_file(file_info, new_name)

        elapsed_ms = (time.perf_counter() - t_start) * 1000
        self._show_response_time(elapsed_ms)

        if success:
            # Undo履歴に追加
            self._history.push(old_path, file_info.path)
            self._undo_action.setEnabled(True)

            # UIを更新
            self._file_panel.refresh()
            self._rename_panel.set_selected_file(file_info)

            self._log_panel.append_log(
                f"✅ リネーム成功: {old_name}  →  {new_name}  ({elapsed_ms:.1f}ms)",
                "success"
            )
        else:
            self._log_panel.append_log(f"❌ リネーム失敗: {error_msg}", "error")
            QMessageBox.warning(self, "リネームエラー", error_msg)

    def _show_batch_preview(self, previews: List[RenamePreview]) -> None:
        """
        一括操作のプレビューダイアログを表示し、OKなら実行する。

        Args:
            previews: RenamePreviewのリスト
        関連変数: _file_mgr, _history, _undo_action, _file_panel
        関連関数: _execute_batch_rename(), _log_panel.append_log()
        """
        if not previews:
            QMessageBox.information(self, "情報", "変更対象がありません")
            return

        dialog = PreviewDialog(previews, self)
        if dialog.exec() == PreviewDialog.DialogCode.Accepted:
            valid = dialog.get_valid_previews()
            if valid:
                self._execute_batch_rename(valid)
            else:
                self._log_panel.append_log("ℹ️ 適用可能な変更がありませんでした", "info")

    def _execute_batch_rename(self, previews: List[RenamePreview]) -> None:
        """
        一括リネームを実行する。
        各ファイルを順次リネームし、成功・失敗をログに記録する。

        Args:
            previews: 実行するRenamePreviewのリスト（競合なし・変更あり）
        関連変数: _file_mgr, _history, _undo_action, _file_panel
        関連関数: _log_panel.append_log(), _show_response_time()
        """
        t_start = time.perf_counter()
        success_count = 0
        fail_count = 0

        for preview in previews:
            old_path = preview.file_info.path
            ok, err = self._file_mgr.rename_file(preview.file_info, preview.new_name)
            if ok:
                self._history.push(old_path, preview.file_info.path)
                success_count += 1
                self._log_panel.append_log(
                    f"✅ {preview.old_name}  →  {preview.new_name}", "success"
                )
            else:
                fail_count += 1
                self._log_panel.append_log(
                    f"❌ {preview.old_name}: {err}", "error"
                )

        elapsed_ms = (time.perf_counter() - t_start) * 1000
        self._show_response_time(elapsed_ms)

        if self._history.can_undo():
            self._undo_action.setEnabled(True)

        self._file_panel.refresh()

        summary = f"🎉 一括リネーム完了: 成功 {success_count} 件"
        if fail_count > 0:
            summary += f" / 失敗 {fail_count} 件"
        summary += f"  ({elapsed_ms:.1f}ms)"
        self._log_panel.append_log(summary, "system")

    # ════════════════════════ Undo ════════════════════════

    def _undo(self) -> None:
        """
        最後のリネーム操作を元に戻す（Ctrl+Z）。
        成功・失敗をログとメッセージボックスで通知する。

        関連変数: _history, _undo_action, _file_panel
        関連関数: _log_panel.append_log(), _show_response_time()
        """
        t_start = time.perf_counter()
        result = self._history.undo()

        elapsed_ms = (time.perf_counter() - t_start) * 1000
        self._show_response_time(elapsed_ms)

        if result is None:
            return

        success, message = result
        if success:
            self._file_panel.refresh()
            self._log_panel.append_log(f"↩ Undo: {message}", "system")
        else:
            self._log_panel.append_log(f"❌ Undoエラー: {message}", "error")
            QMessageBox.warning(self, "Undoエラー", message)

        # Undo可能状態を更新
        self._undo_action.setEnabled(self._history.can_undo())

    # ════════════════════════ ログ ════════════════════════

    def _toggle_log(self) -> None:
        """
        ログパネルの表示/非表示を切り替える。

        関連変数: _log_panel, _config
        """
        visible = not self._log_panel.isVisible()
        self._log_panel.setVisible(visible)
        self._config.set("log_visible", visible)

    # ════════════════════════ 応答時間表示 ════════════════════════

    def _show_response_time(self, elapsed_ms: float) -> None:
        """
        ステータスバーの応答時間ラベルを更新する。
        1秒以上かかった場合は警告色で表示する。

        Args:
            elapsed_ms: 処理時間（ミリ秒）
        関連変数: _response_label
        """
        if elapsed_ms < 1000:
            text = f"⏱ {elapsed_ms:.1f} ms"
        else:
            text = f"⏱ {elapsed_ms / 1000:.2f} s ⚠"

        self._response_label.setText(text)

    # ════════════════════════ ウィンドウイベント ════════════════════════

    def closeEvent(self, event) -> None:
        """
        ウィンドウ終了時に設定を自動保存する。

        Args:
            event: クローズイベント
        関連関数: _save_settings()
        """
        self._save_settings()
        self._log_panel.append_log("🌙 アプリケーションを終了します", "system")
        event.accept()
