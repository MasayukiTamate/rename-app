"""
ログパネルモジュール
役割: アプリケーションの操作ログを時系列で表示するドックウィジェット。
      設定でON/OFFの切り替えが可能。
関連クラス: LogPanel（QDockWidget継承）
"""

from PyQt6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QPushButton, QLabel
)
from PyQt6.QtCore import Qt, QDateTime
from PyQt6.QtGui import QTextCharFormat, QTextCursor, QColor


class LogPanel(QDockWidget):
    """
    ログメッセージを表示するドックウィジェット。
    ログレベルに応じた色付き表示を行い、件数カウントも管理する。
    ドックウィジェットはメインウィンドウ下部に配置される。

    関連変数:
        _text_edit  - ログ表示用テキストエリア
        _log_count  - 累計ログ件数
        _count_label - ログ件数表示ラベル
    関連関数: append_log(), clear_log()
    """

    # ログレベル別の表示色（ダークテーマ対応）
    LOG_COLORS = {
        "info":    "#89b4fa",  # 青（通常情報）
        "success": "#a6e3a1",  # 緑（成功）
        "warning": "#fab387",  # 橙（警告）
        "error":   "#f38ba8",  # 赤（エラー）
        "system":  "#cba6f7",  # 紫（システム）
    }

    def __init__(self, parent=None):
        """
        初期化。ドックウィジェットのタイトルとUI構築を行う。

        Args:
            parent: 親ウィジェット（MainWindow）
        関連変数: _text_edit, _log_count, _count_label
        関連関数: _setup_ui()
        """
        super().__init__("📋 ログ", parent)
        self._log_count: int = 0  # ログ件数カウンター
        self._setup_ui()
        # ドックの配置可能エリアを設定（下部・左側のみ）
        self.setAllowedAreas(
            Qt.DockWidgetArea.BottomDockWidgetArea |
            Qt.DockWidgetArea.LeftDockWidgetArea
        )
        self.setMinimumHeight(120)

    def _setup_ui(self) -> None:
        """
        ログパネルのUIを構築する。
        テキストエリアとツールバー（件数表示・クリアボタン）を配置する。

        関連変数: _text_edit, _count_label
        関連関数: clear_log()
        """
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(4)

        # ── ツールバー（件数表示 + クリアボタン） ──
        toolbar = QHBoxLayout()

        self._count_label = QLabel("0 件")      # ログ件数表示ラベル
        self._count_label.setObjectName("logCountLabel")

        clear_btn = QPushButton("🗑 クリア")
        clear_btn.setObjectName("clearLogBtn")
        clear_btn.setFixedWidth(90)
        clear_btn.setToolTip("ログをすべて消去する")
        clear_btn.clicked.connect(self.clear_log)

        toolbar.addWidget(self._count_label)
        toolbar.addStretch()
        toolbar.addWidget(clear_btn)

        # ── ログ表示テキストエリア ──
        self._text_edit = QTextEdit()           # ログ表示エリア
        self._text_edit.setReadOnly(True)       # 読み取り専用
        self._text_edit.setObjectName("logTextEdit")

        layout.addLayout(toolbar)
        layout.addWidget(self._text_edit)
        self.setWidget(container)

    def append_log(self, message: str, level: str = "info") -> None:
        """
        ログメッセージを末尾に追加する。
        レベルに応じて文字色が変わり、タイムスタンプを自動付与する。

        Args:
            message: 表示するログメッセージ
            level:   ログレベル（"info" / "success" / "warning" / "error" / "system"）
        関連変数: _text_edit, _log_count, _count_label, LOG_COLORS
        """
        self._log_count += 1
        timestamp = QDateTime.currentDateTime().toString("HH:mm:ss")
        color_code = self.LOG_COLORS.get(level, self.LOG_COLORS["info"])

        # テキストカーソルを末尾に移動して色付きテキストを挿入
        cursor = self._text_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)

        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color_code))
        cursor.setCharFormat(fmt)
        cursor.insertText(f"[{timestamp}] {message}\n")

        # スクロールを末尾に追従させる
        self._text_edit.setTextCursor(cursor)
        self._text_edit.ensureCursorVisible()

        # 件数ラベルを更新
        self._count_label.setText(f"{self._log_count} 件")

    def clear_log(self) -> None:
        """
        ログの全内容を消去してカウントをリセットする。

        関連変数: _text_edit, _log_count, _count_label
        """
        self._text_edit.clear()
        self._log_count = 0
        self._count_label.setText("0 件")
