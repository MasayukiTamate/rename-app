"""
プレビューダイアログモジュール
役割: リネーム操作の変更前・変更後をテーブル形式で確認するダイアログ。
      競合がある行は赤色表示し、OKを押すと有効な変更のみ返す。
関連クラス: PreviewDialog（QDialog継承）
"""

from typing import List

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QDialogButtonBox,
    QHeaderView
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

from core.rename_operations import RenamePreview


class PreviewDialog(QDialog):
    """
    リネームプレビューを表示する確認ダイアログ。
    変更前・変更後のファイル名を一覧表示し、競合がある行を赤色で強調する。

    関連変数:
        _previews - RenamePreviewのリスト（表示データ）
        _table    - 変更内容を表示するテーブルウィジェット
    関連関数: _setup_ui(), _populate_table(), get_valid_previews()
    """

    def __init__(self, previews: List[RenamePreview], parent=None):
        """
        初期化。プレビューデータを受け取ってダイアログを構築する。

        Args:
            previews: RenamePreviewのリスト
            parent:   親ウィジェット
        関連変数: _previews, _table
        関連関数: _setup_ui(), _populate_table()
        """
        super().__init__(parent)
        self._previews = previews  # 表示するプレビューデータ
        self.setWindowTitle("👁 リネーム プレビュー")
        self.setMinimumSize(700, 480)
        self.setModal(True)
        self._setup_ui()
        self._populate_table()

    def _setup_ui(self) -> None:
        """
        ダイアログのUIを構築する。
        ヘッダー、件数サマリー、テーブル、OK/キャンセルボタンを配置する。

        関連変数: _previews, _table
        """
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 12)

        # ── ヘッダーラベル ──
        header = QLabel("✨ 以下の変更を適用しますか？")
        header.setObjectName("previewHeader")

        # ── 件数サマリー ──
        total = len(self._previews)
        changed = sum(1 for p in self._previews if p.old_name != p.new_name)
        conflicts = sum(1 for p in self._previews if p.has_conflict)
        unchanged = total - changed

        summary_parts = [f"対象: {total} 件", f"変更: {changed} 件"]
        if unchanged > 0:
            summary_parts.append(f"変更なし: {unchanged} 件")
        if conflicts > 0:
            summary_parts.append(f"⚠️ 競合（スキップ）: {conflicts} 件")

        summary = QLabel("  |  ".join(summary_parts))
        summary.setObjectName("previewSummary")

        # ── テーブル ──
        self._table = QTableWidget()           # 変更内容を表示するテーブル
        self._table.setColumnCount(2)
        self._table.setHorizontalHeaderLabels(["変更前", "変更後"])
        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(True)

        # ── OK / キャンセルボタン ──
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        btn_box.button(QDialogButtonBox.StandardButton.Ok).setText("✅ 適用する")
        btn_box.button(QDialogButtonBox.StandardButton.Cancel).setText("❌ キャンセル")
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)

        layout.addWidget(header)
        layout.addWidget(summary)
        layout.addWidget(self._table)
        layout.addWidget(btn_box)

    def _populate_table(self) -> None:
        """
        テーブルにプレビューデータを表示する。
        - 変更なし行: グレー表示
        - 競合あり行: 赤色表示 + ツールチップ
        - 通常の変更行: 緑色の変更後表示

        関連変数: _previews, _table
        """
        self._table.setRowCount(len(self._previews))

        COLOR_UNCHANGED = QColor("#585b70")   # 変更なし行の色
        COLOR_CONFLICT  = QColor("#f38ba8")   # 競合あり行の色
        COLOR_NEW_NAME  = QColor("#a6e3a1")   # 変更後ファイル名の色

        for row, preview in enumerate(self._previews):
            old_item = QTableWidgetItem(preview.old_name)
            new_item = QTableWidgetItem(preview.new_name)

            if preview.has_conflict:
                # 競合あり → 赤色 + ツールチップで警告
                for item in (old_item, new_item):
                    item.setForeground(COLOR_CONFLICT)
                    item.setToolTip("⚠️ 同名との競合があります。この変更はスキップされます")
            elif preview.old_name == preview.new_name:
                # 変更なし → グレー
                for item in (old_item, new_item):
                    item.setForeground(COLOR_UNCHANGED)
            else:
                # 通常の変更 → 変更後のみ緑色
                new_item.setForeground(COLOR_NEW_NAME)

            self._table.setItem(row, 0, old_item)
            self._table.setItem(row, 1, new_item)

    def get_valid_previews(self) -> List[RenamePreview]:
        """
        実際に適用できるプレビュー（競合なし・変更あり）のみを返す。
        OKボタン押下後にMainWindowがこのメソッドを呼び出して実行対象を取得する。

        Returns:
            競合なし＆変更ありのRenamePreviewリスト
        関連変数: _previews
        """
        return [
            p for p in self._previews
            if not p.has_conflict and p.old_name != p.new_name
        ]
