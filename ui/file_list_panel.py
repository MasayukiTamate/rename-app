"""
ファイルリストパネルモジュール
役割: フォルダ内のファイルをテーブル形式で表示する。
      チェックボックス選択、サムネイル表示（ON/OFF）、拡張子フィルター、ソートを提供する。
関連クラス: FileListPanel（QWidget継承）, ThumbnailLoader（QThread継承）
"""

import os
from pathlib import Path
from typing import List, Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QComboBox, QPushButton, QLabel, QHeaderView, QAbstractItemView,
    QCheckBox, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, pyqtSlot, QSize
from PyQt6.QtGui import QPixmap, QIcon

from core.file_manager import FileInfo, FileManager


class ThumbnailLoader(QThread):
    """
    サムネイルを非同期（バックグラウンドスレッド）で読み込むクラス。
    UIスレッドをブロックせずにサムネイルを生成する。

    シグナル:
        thumbnail_ready - (row: int, pixmap: QPixmap) サムネイル準備完了
    関連変数: _files, _size, _running
    関連関数: run(), stop()
    """

    thumbnail_ready = pyqtSignal(int, QPixmap)  # (行インデックス, サムネイル画像)

    def __init__(self, files: List[FileInfo], size: int, parent=None):
        """
        初期化。

        Args:
            files:  サムネイルを読み込む対象ファイルのリスト（画像のみ対象）
            size:   サムネイル表示サイズ（ピクセル）
            parent: 親オブジェクト
        関連変数: _files, _size, _running
        """
        super().__init__(parent)
        self._files: List[FileInfo] = files  # サムネイル生成対象ファイルリスト
        self._size: int = size               # サムネイルサイズ
        self._running: bool = True           # スレッド実行中フラグ

    def run(self) -> None:
        """
        バックグラウンドでサムネイルを読み込み、完成次第シグナルを発火する。
        画像ファイルのみ対象。読み込みに失敗した場合はスキップする。

        関連変数: _files, _size, _running
        シグナル: thumbnail_ready
        """
        for row, file_info in enumerate(self._files):
            if not self._running:
                break
            if file_info.is_image:
                try:
                    pixmap = QPixmap(str(file_info.path))
                    if not pixmap.isNull():
                        pixmap = pixmap.scaled(
                            self._size, self._size,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation
                        )
                        self.thumbnail_ready.emit(row, pixmap)
                except Exception:
                    pass  # 読み込みエラーはスキップ

    def stop(self) -> None:
        """
        スレッドの実行を停止する。

        関連変数: _running
        """
        self._running = False


class FileListPanel(QWidget):
    """
    ファイル一覧をテーブルで表示するパネルクラス。
    チェックボックス選択・サムネイル表示・フィルター・ソートを統合的に管理する。

    シグナル:
        file_selected       - (FileInfo) ファイルが選択された
        selection_changed   - () チェック状態が変化した
        folder_reloaded     - () フォルダが再読み込みされた
    関連変数:
        _file_manager    - ファイル管理オブジェクト
        _current_files   - 現在表示中のFileInfoリスト（フィルター・ソート済み）
        _thumbnail_size  - サムネイルサイズ
        _thumb_enabled   - サムネイル表示フラグ
        _thumb_loader    - サムネイル非同期読み込みスレッド
    関連関数: load_folder(), refresh(), set_thumbnail_enabled(), get_checked_files()
    """

    file_selected     = pyqtSignal(object)  # (FileInfo)
    selection_changed = pyqtSignal()
    folder_reloaded   = pyqtSignal()

    # テーブルの列定義
    COL_CHECK = 0   # チェックボックス列
    COL_THUMB = 1   # サムネイル列
    COL_NAME  = 2   # ファイル名列
    COL_EXT   = 3   # 拡張子列
    COL_SIZE  = 4   # サイズ列

    def __init__(self, file_manager: FileManager, parent=None):
        """
        初期化。

        Args:
            file_manager: FileManagerオブジェクト（外部から注入）
            parent:       親ウィジェット
        関連変数: _file_manager, _current_files, _thumbnail_size, _thumb_enabled, _thumb_loader
        関連関数: _setup_ui()
        """
        super().__init__(parent)
        self._file_manager: FileManager = file_manager  # ファイル管理（DI）
        self._current_files: List[FileInfo] = []        # 現在表示中のファイルリスト
        self._thumbnail_size: int = 60                  # サムネイルサイズ（ピクセル）
        self._thumb_enabled: bool = True                # サムネイル表示フラグ
        self._thumb_loader: Optional[ThumbnailLoader] = None  # 非同期サムネイルローダー
        self._setup_ui()

    def _setup_ui(self) -> None:
        """
        ファイルリストパネルのUIを構築する。
        フィルター・ソートバー、テーブル、ステータスバーを配置する。

        関連変数: _filter_combo, _sort_combo, _sort_order_btn, _thumb_toggle,
                  _table, _status_label
        関連関数: _on_filter_changed(), _on_sort_changed(), _toggle_sort_order(),
                  _toggle_thumbnail()
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # ── フィルター・ソートバー ──
        bar = QHBoxLayout()
        bar.setSpacing(6)

        # フィルター（拡張子）
        bar.addWidget(QLabel("フィルター:"))
        self._filter_combo = QComboBox()
        self._filter_combo.setObjectName("filterCombo")
        self._filter_combo.setMinimumWidth(100)
        self._filter_combo.setToolTip("表示するファイルの種類を絞り込む")
        self._filter_combo.currentTextChanged.connect(self._on_filter_changed)
        bar.addWidget(self._filter_combo)

        # ソート基準
        bar.addWidget(QLabel("ソート:"))
        self._sort_combo = QComboBox()
        self._sort_combo.setObjectName("sortCombo")
        self._sort_combo.setMinimumWidth(90)
        for key, label in FileManager.SORT_OPTIONS.items():
            self._sort_combo.addItem(label, key)
        self._sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        bar.addWidget(self._sort_combo)

        # 昇順/降順切り替えボタン
        self._sort_order_btn = QPushButton("↑")
        self._sort_order_btn.setObjectName("sortOrderBtn")
        self._sort_order_btn.setFixedWidth(36)
        self._sort_order_btn.setToolTip("昇順/降順を切り替え")
        self._sort_order_btn.clicked.connect(self._toggle_sort_order)
        self._sort_asc = True  # True=昇順, False=降順
        bar.addWidget(self._sort_order_btn)

        # サムネイル切り替えボタン
        self._thumb_toggle = QPushButton("🖼 ON")
        self._thumb_toggle.setObjectName("thumbToggle")
        self._thumb_toggle.setFixedWidth(65)
        self._thumb_toggle.setToolTip("サムネイル表示をON/OFFする")
        self._thumb_toggle.clicked.connect(self._toggle_thumbnail)
        bar.addWidget(self._thumb_toggle)

        # 全選択/全解除ボタン
        select_all_btn = QPushButton("全選択")
        select_all_btn.setFixedWidth(60)
        select_all_btn.clicked.connect(self._select_all)
        deselect_btn = QPushButton("全解除")
        deselect_btn.setFixedWidth(60)
        deselect_btn.clicked.connect(self._deselect_all)
        bar.addWidget(select_all_btn)
        bar.addWidget(deselect_btn)
        bar.addStretch()

        # ── テーブル ──
        self._table = QTableWidget()
        self._table.setObjectName("fileTable")
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(["✓", "🖼", "ファイル名", "拡張子", "サイズ"])
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setSortingEnabled(False)  # ソートは自前で行う

        # 列幅設定
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(self.COL_CHECK, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(self.COL_THUMB,  QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(self.COL_NAME,   QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_EXT,    QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(self.COL_SIZE,   QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(self.COL_CHECK, 36)
        self._table.setColumnWidth(self.COL_THUMB,  70)
        self._table.setColumnWidth(self.COL_EXT,    70)
        self._table.setColumnWidth(self.COL_SIZE,   80)

        self._table.itemClicked.connect(self._on_item_clicked)

        # ── ステータスバー（件数表示） ──
        self._status_label = QLabel("ファイルを開いていません")
        self._status_label.setObjectName("listStatusLabel")

        layout.addLayout(bar)
        layout.addWidget(self._table)
        layout.addWidget(self._status_label)

    # ────────────────────────── 公開メソッド ──────────────────────────

    def load_folder(self, folder_path: str) -> None:
        """
        フォルダを読み込んでファイル一覧を更新する。
        フィルタードロップダウンの選択肢も更新する。

        Args:
            folder_path: 読み込むフォルダのパス
        関連変数: _file_manager, _filter_combo
        関連関数: _rebuild_filter_combo(), refresh()
        """
        self._file_manager.load_folder(folder_path)
        self._rebuild_filter_combo()
        self.refresh()
        self.folder_reloaded.emit()

    def refresh(self) -> None:
        """
        現在のフィルター・ソート設定でテーブルを再描画する。
        サムネイルも非同期で再読み込みする。

        関連変数: _current_files, _file_manager, _table
        関連関数: _populate_table(), _start_thumbnail_loading()
        """
        sort_key = self._sort_combo.currentData() or "name"
        order = "asc" if self._sort_asc else "desc"
        self._current_files = self._file_manager.get_files(sort_by=sort_key, sort_order=order)
        self._populate_table()
        if self._thumb_enabled:
            self._start_thumbnail_loading()
        self._update_status()

    def set_thumbnail_enabled(self, enabled: bool) -> None:
        """
        サムネイル表示のON/OFFを設定する。

        Args:
            enabled: True=表示 / False=非表示
        関連変数: _thumb_enabled, _thumb_toggle, _table
        関連関数: refresh()
        """
        self._thumb_enabled = enabled
        self._thumb_toggle.setText("🖼 ON" if enabled else "🖼 OFF")
        self._table.setColumnWidth(self.COL_THUMB, 70 if enabled else 0)
        self._table.setColumnHidden(self.COL_THUMB, not enabled)
        if enabled:
            self._start_thumbnail_loading()

    def set_thumbnail_size(self, size: int) -> None:
        """
        サムネイルの表示サイズを変更する。

        Args:
            size: サムネイルサイズ（ピクセル）
        関連変数: _thumbnail_size
        """
        self._thumbnail_size = size

    def get_checked_files(self) -> List[FileInfo]:
        """
        チェックボックスがONのファイル一覧を返す。
        一括操作の対象ファイルリスト取得に使用する。

        Returns:
            チェック済みFileInfoリスト
        関連変数: _current_files
        """
        return [f for f in self._current_files if f.is_checked]

    def get_all_files(self) -> List[FileInfo]:
        """
        現在表示中の全ファイルリストを返す。

        Returns:
            全FileInfoリスト
        関連変数: _current_files
        """
        return list(self._current_files)

    def apply_settings(self, settings: dict) -> None:
        """
        設定辞書からUIの表示状態を復元する（起動時に呼び出す）。

        Args:
            settings: ConfigManager.get_all() の戻り値
        関連変数: _thumb_enabled, _thumbnail_size, _sort_asc, _sort_combo, _filter_combo
        関連関数: set_thumbnail_enabled(), set_thumbnail_size()
        """
        self.set_thumbnail_enabled(settings.get("thumbnail_enabled", True))
        self.set_thumbnail_size(settings.get("thumbnail_size", 60))
        # ソートの復元
        sort_by = settings.get("sort_by", "name")
        for i in range(self._sort_combo.count()):
            if self._sort_combo.itemData(i) == sort_by:
                self._sort_combo.setCurrentIndex(i)
                break
        self._sort_asc = (settings.get("sort_order", "asc") == "asc")
        self._sort_order_btn.setText("↑" if self._sort_asc else "↓")

    def get_display_settings(self) -> dict:
        """
        現在のフィルター・ソート設定を辞書で返す（設定保存用）。

        Returns:
            設定辞書
        関連変数: _filter_combo, _sort_combo, _sort_asc, _thumb_enabled, _thumbnail_size
        """
        return {
            "file_filter": self._filter_combo.currentData() or "all",
            "sort_by": self._sort_combo.currentData() or "name",
            "sort_order": "asc" if self._sort_asc else "desc",
            "thumbnail_enabled": self._thumb_enabled,
            "thumbnail_size": self._thumbnail_size,
        }

    # ────────────────────────── プライベートメソッド ──────────────────────────

    def _populate_table(self) -> None:
        """
        テーブルをファイルリストの内容で再構築する。
        サムネイルは別途非同期で読み込む。

        関連変数: _current_files, _table, _thumbnail_size, _thumb_enabled
        """
        self._table.blockSignals(True)
        self._table.setRowCount(len(self._current_files))
        row_height = max(self._thumbnail_size + 4, 28) if self._thumb_enabled else 28

        for row, file_info in enumerate(self._current_files):
            self._table.setRowHeight(row, row_height)

            # チェックボックス列
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            chk.setCheckState(
                Qt.CheckState.Checked if file_info.is_checked else Qt.CheckState.Unchecked
            )
            self._table.setItem(row, self.COL_CHECK, chk)

            # サムネイル列（画像の場合はプレースホルダー、後で非同期で更新）
            thumb_item = QTableWidgetItem()
            thumb_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if not file_info.is_image:
                thumb_item.setText("📄")
            self._table.setItem(row, self.COL_THUMB, thumb_item)

            # ファイル名列
            name_item = QTableWidgetItem(file_info.name)
            name_item.setData(Qt.ItemDataRole.UserRole, row)  # 行インデックスを保存
            self._table.setItem(row, self.COL_NAME, name_item)

            # 拡張子列
            ext_item = QTableWidgetItem(file_info.extension)
            ext_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(row, self.COL_EXT, ext_item)

            # サイズ列
            size_str = self._format_size(file_info.size)
            size_item = QTableWidgetItem(size_str)
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._table.setItem(row, self.COL_SIZE, size_item)

        self._table.blockSignals(False)

    def _start_thumbnail_loading(self) -> None:
        """
        サムネイルの非同期読み込みを開始する。
        既存のローダースレッドが実行中の場合は停止してから新規開始する。

        関連変数: _thumb_loader, _current_files, _thumbnail_size
        関連関数: _on_thumbnail_ready()
        """
        if self._thumb_loader and self._thumb_loader.isRunning():
            self._thumb_loader.stop()
            self._thumb_loader.wait(500)

        self._thumb_loader = ThumbnailLoader(
            list(self._current_files), self._thumbnail_size
        )
        self._thumb_loader.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._thumb_loader.start()

    @pyqtSlot(int, QPixmap)
    def _on_thumbnail_ready(self, row: int, pixmap: QPixmap) -> None:
        """
        サムネイル読み込み完了時にテーブルに画像を設定する。

        Args:
            row:    テーブルの行インデックス
            pixmap: 読み込まれたサムネイル画像
        関連変数: _table
        """
        if row < self._table.rowCount():
            item = self._table.item(row, self.COL_THUMB)
            if item:
                item.setIcon(QIcon(pixmap))
                item.setText("")

    def _on_item_clicked(self, item: QTableWidgetItem) -> None:
        """
        テーブルのアイテムクリック時の処理。
        チェックボックス列クリックはチェック状態を更新、それ以外は行のファイルを選択する。

        Args:
            item: クリックされたQTableWidgetItem
        関連変数: _current_files, _table
        シグナル: file_selected, selection_changed
        """
        row = item.row()
        if row >= len(self._current_files):
            return

        file_info = self._current_files[row]

        if item.column() == self.COL_CHECK:
            # チェックボックス列: チェック状態を FileInfo に反映
            file_info.is_checked = (item.checkState() == Qt.CheckState.Checked)
            self.selection_changed.emit()
        else:
            # その他の列: ファイル選択シグナルを発火
            self.file_selected.emit(file_info)

    def _rebuild_filter_combo(self) -> None:
        """
        ファイルの拡張子一覧からフィルタードロップダウンを再構築する。
        先頭に「全て」を追加する。

        関連変数: _filter_combo, _file_manager
        """
        self._filter_combo.blockSignals(True)
        self._filter_combo.clear()
        self._filter_combo.addItem("全て", "all")
        for ext in self._file_manager.get_extensions():
            self._filter_combo.addItem(ext, ext)
        self._filter_combo.blockSignals(False)

    def _on_filter_changed(self, text: str) -> None:
        """
        フィルタードロップダウン変更時にテーブルを更新する。

        Args:
            text: 選択されたテキスト（使用しない）
        関連変数: _filter_combo, _file_manager
        関連関数: refresh()
        """
        ext = self._filter_combo.currentData() or "all"
        self._file_manager.get_files(filter_ext=ext)
        self.refresh()

    def _on_sort_changed(self) -> None:
        """
        ソート基準変更時にテーブルを更新する。

        関連関数: refresh()
        """
        self.refresh()

    def _toggle_sort_order(self) -> None:
        """
        昇順/降順を切り替えてテーブルを更新する。

        関連変数: _sort_asc, _sort_order_btn
        関連関数: refresh()
        """
        self._sort_asc = not self._sort_asc
        self._sort_order_btn.setText("↑" if self._sort_asc else "↓")
        self.refresh()

    def _toggle_thumbnail(self) -> None:
        """
        サムネイル表示をON/OFFする。

        関連変数: _thumb_enabled
        関連関数: set_thumbnail_enabled()
        """
        self.set_thumbnail_enabled(not self._thumb_enabled)

    def _select_all(self) -> None:
        """
        全ファイルのチェックをONにする。

        関連変数: _current_files, _table
        シグナル: selection_changed
        """
        for i, file_info in enumerate(self._current_files):
            file_info.is_checked = True
            item = self._table.item(i, self.COL_CHECK)
            if item:
                item.setCheckState(Qt.CheckState.Checked)
        self.selection_changed.emit()

    def _deselect_all(self) -> None:
        """
        全ファイルのチェックをOFFにする。

        関連変数: _current_files, _table
        シグナル: selection_changed
        """
        for i, file_info in enumerate(self._current_files):
            file_info.is_checked = False
            item = self._table.item(i, self.COL_CHECK)
            if item:
                item.setCheckState(Qt.CheckState.Unchecked)
        self.selection_changed.emit()

    def _update_status(self) -> None:
        """
        ステータスラベルのファイル件数表示を更新する。

        関連変数: _status_label, _current_files
        """
        total = self._file_manager.get_file_count()
        shown = len(self._current_files)
        checked = sum(1 for f in self._current_files if f.is_checked)
        if total == shown:
            text = f"{total} 件  |  チェック: {checked} 件"
        else:
            text = f"{shown} 件表示 / 全 {total} 件  |  チェック: {checked} 件"
        self._status_label.setText(text)

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """
        ファイルサイズを人間が読みやすい形式にフォーマットする。

        Args:
            size_bytes: ファイルサイズ（バイト）
        Returns:
            フォーマット済みサイズ文字列（例: "1.2 MB"）
        """
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 ** 2:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 ** 3:
            return f"{size_bytes / 1024 ** 2:.1f} MB"
        else:
            return f"{size_bytes / 1024 ** 3:.1f} GB"
