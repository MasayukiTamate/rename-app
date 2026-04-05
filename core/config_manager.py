"""
設定管理モジュール
役割: アプリケーションの全設定をJSONファイルに保存・読み込みする。
      起動時に設定を復元し、変更時に自動保存する。
関連ファイル: config.json
"""

import json
import os


class ConfigManager:
    """
    アプリケーション設定を管理するクラス。
    全ての設定項目をJSONファイルで永続化する。

    関連変数: config_path (設定ファイルパス), _config (設定辞書)
    関連関数: load(), save(), get(), set(), get_all()
    """

    # デフォルト設定値（全ての設定キーをここで定義）
    DEFAULT_CONFIG = {
        # ウィンドウ設定
        "window_width": 1280,        # ウィンドウ幅（ピクセル）
        "window_height": 800,        # ウィンドウ高さ（ピクセル）
        "window_x": 100,             # ウィンドウX座標
        "window_y": 100,             # ウィンドウY座標
        # フォルダ設定
        "last_folder": "",           # 最後に開いたフォルダパス
        # 表示設定
        "thumbnail_enabled": True,   # サムネイル表示ON/OFF
        "thumbnail_size": 80,        # サムネイルサイズ（ピクセル）
        "log_visible": True,         # ログウィンドウ表示ON/OFF
        # ファイルフィルター・ソート設定
        "file_filter": "all",        # ファイルフィルター（"all" or 拡張子文字列）
        "sort_by": "name",           # ソート基準（"name","ext","size","date"）
        "sort_order": "asc",         # ソート順（"asc"=昇順 / "desc"=降順）
        # 一括操作: プレフィックス/サフィックス
        "prefix_text": "",           # プレフィックス入力テキスト
        "suffix_text": "",           # サフィックス入力テキスト
        # 一括操作: 連番
        "sequential_start": 1,       # 連番開始番号
        "sequential_digits": 3,      # 連番桁数（ゼロ埋め）
        "sequential_separator": "_", # 連番と名前の区切り文字
        "sequential_fixed_name": "", # 固定名（空=元のファイル名を使用）
        "sequential_position": 0,    # 連番位置（0=後ろ / 1=前）
        # 一括操作: 置換
        "replace_from": "",          # 置換元テキスト
        "replace_to": "",            # 置換先テキスト
        "replace_case_sensitive": False,  # 大文字小文字区別
        "replace_use_regex": False,  # 正規表現使用
    }

    def __init__(self, config_path: str):
        """
        初期化。設定ファイルが存在すればロード、なければデフォルト設定を使用。

        Args:
            config_path: 設定ファイルのパス文字列
        関連変数: config_path, _config
        関連関数: load()
        """
        self.config_path = config_path  # 設定ファイルのパス
        self._config: dict = {}         # 設定値を保持する辞書
        self.load()

    def load(self) -> None:
        """
        設定ファイル(JSON)から設定を読み込む。
        ファイルが存在しない or 壊れている場合はデフォルト設定を使用。

        関連変数: config_path, _config, DEFAULT_CONFIG
        """
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                # デフォルト設定をベースに、保存済み設定で上書きする
                self._config = {**self.DEFAULT_CONFIG, **loaded}
            except (json.JSONDecodeError, IOError):
                self._config = dict(self.DEFAULT_CONFIG)
        else:
            self._config = dict(self.DEFAULT_CONFIG)

    def save(self) -> None:
        """
        現在の設定をJSONファイルに保存する。
        ファイルが存在しない場合は自動作成する。

        関連変数: config_path, _config
        """
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"[ConfigManager] 設定保存エラー: {e}")

    def get(self, key: str, default=None):
        """
        設定値を取得する。

        Args:
            key: 設定キー名
            default: キーが存在しない場合のデフォルト値
        Returns:
            設定値
        関連変数: _config
        """
        return self._config.get(key, default)

    def set(self, key: str, value) -> None:
        """
        設定値を更新し、即座にファイルに保存する。

        Args:
            key: 設定キー名
            value: 設定値
        関連変数: _config
        関連関数: save()
        """
        self._config[key] = value
        self.save()

    def set_many(self, updates: dict) -> None:
        """
        複数の設定値を一括更新して保存する。
        個別のset()呼び出しよりもファイル書き込み回数を減らせる。

        Args:
            updates: {キー: 値} の辞書
        関連変数: _config
        関連関数: save()
        """
        self._config.update(updates)
        self.save()

    def get_all(self) -> dict:
        """
        全設定値を辞書のコピーとして返す。

        Returns:
            設定辞書のコピー
        関連変数: _config
        """
        return dict(self._config)
