"""
エントリーポイント
役割: アプリケーションを起動する。設定ファイルを読み込み、スタイルシートを適用して
      メインウィンドウを表示する。
"""

import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from core.config_manager import ConfigManager
from ui.main_window import MainWindow

# ── パス設定 ──
# このファイルが存在するディレクトリをベースパスとして使用する
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # アプリルートディレクトリ
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")     # 設定ファイルパス
STYLE_PATH = os.path.join(BASE_DIR, "resources", "style.qss")  # スタイルシートパス


def load_stylesheet(path: str) -> str:
    """
    QSSスタイルシートファイルを読み込んで文字列として返す。
    ファイルが存在しない場合は空文字列を返す。

    Args:
        path: スタイルシートファイルのパス
    Returns:
        QSS文字列（読み込み失敗時は空文字列）
    """
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except IOError as e:
            print(f"[main] スタイルシート読み込みエラー: {e}")
    return ""


def main() -> None:
    """
    アプリケーションのエントリーポイント。
    QApplication を初期化し、設定・スタイルを適用してメインウィンドウを起動する。

    関連変数: BASE_DIR, CONFIG_PATH, STYLE_PATH
    関連クラス: ConfigManager, MainWindow
    """
    # QApplicationの作成（sys.argvは必ず渡す）
    app = QApplication(sys.argv)
    app.setApplicationName("Re-Name")
    app.setOrganizationName("ReNameApp")

    # フォント設定（日本語対応）
    font = QFont("Yu Gothic UI", 10)
    app.setFont(font)

    # スタイルシートの適用
    stylesheet = load_stylesheet(STYLE_PATH)
    if stylesheet:
        app.setStyleSheet(stylesheet)

    # 設定ファイルの読み込み
    config = ConfigManager(CONFIG_PATH)

    # メインウィンドウの作成・表示
    window = MainWindow(config)
    window.show()

    # イベントループ開始
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
