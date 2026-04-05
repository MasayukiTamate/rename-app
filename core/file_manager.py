"""
ファイル管理モジュール
役割: 指定フォルダのファイルをスキャンし、フィルタリング・ソート・リネームを行う。
      サブフォルダは対象外。
関連クラス: FileInfo（ファイル情報データクラス）, FileManager（管理クラス）
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

# サムネイル表示対象の画像拡張子セット
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".tif", ".webp", ".ico"}


@dataclass
class FileInfo:
    """
    ファイル1件分の情報を保持するデータクラス。

    関連変数:
        path          - ファイルのフルパス（Pathオブジェクト）
        name          - ファイル名（拡張子含む）
        extension     - 拡張子（小文字、ドット付き例: ".jpg"）
        size          - ファイルサイズ（バイト）
        modified_time - 更新日時（Unixタイムスタンプ）
        is_image      - 画像ファイルかどうか（サムネイル表示判定に使用）
        is_checked    - チェックボックス選択状態
    """
    path: Path
    name: str
    extension: str
    size: int
    modified_time: float
    is_image: bool
    is_checked: bool = False


class FileManager:
    """
    フォルダ内のファイルを管理するクラス。
    ファイルのスキャン、フィルタリング、ソート、リネーム実行を担当する。

    関連変数:
        folder_path  - 現在開いているフォルダのパス
        _files       - スキャンしたFileInfoの内部リスト（フィルタ前）
        _sort_by     - ソート基準（"name"/"ext"/"size"/"date"）
        _sort_order  - ソート順（"asc"=昇順 / "desc"=降順）
        _filter_ext  - フィルター拡張子（"all" or ".jpg"等）
    関連関数: load_folder(), get_files(), get_extensions(), rename_file(), reload()
    """

    # ソート選択肢の表示名マッピング
    SORT_OPTIONS = {
        "name": "ファイル名",
        "ext":  "拡張子",
        "size": "サイズ",
        "date": "更新日時",
    }

    def __init__(self):
        """
        初期化。フォルダ未選択状態で起動する。

        関連変数: folder_path, _files, _sort_by, _sort_order, _filter_ext
        """
        self.folder_path: Optional[Path] = None  # 現在開いているフォルダ
        self._files: List[FileInfo] = []          # スキャン済みファイルリスト（生データ）
        self._sort_by: str = "name"               # 現在のソート基準
        self._sort_order: str = "asc"             # 現在のソート順
        self._filter_ext: str = "all"             # 現在のフィルター拡張子

    def load_folder(self, folder_path: str) -> List["FileInfo"]:
        """
        指定フォルダのファイルをスキャンしてリストを構築する。
        サブフォルダは対象外（ファイルのみ）。

        Args:
            folder_path: スキャン対象フォルダのパス文字列
        Returns:
            現在のフィルター・ソート設定を適用したFileInfoリスト
        関連変数: folder_path, _files
        関連関数: get_files()
        """
        self.folder_path = Path(folder_path)
        self._files = []

        if not self.folder_path.exists() or not self.folder_path.is_dir():
            return []

        for item in self.folder_path.iterdir():
            if item.is_file():  # ファイルのみ（サブフォルダは除外）
                try:
                    stat = item.stat()
                    ext = item.suffix.lower()
                    self._files.append(FileInfo(
                        path=item,
                        name=item.name,
                        extension=ext,
                        size=stat.st_size,
                        modified_time=stat.st_mtime,
                        is_image=(ext in IMAGE_EXTENSIONS),
                        is_checked=False,
                    ))
                except OSError:
                    pass  # アクセス不可ファイルはスキップ

        return self.get_files()

    def get_files(self,
                  filter_ext: Optional[str] = None,
                  sort_by: Optional[str] = None,
                  sort_order: Optional[str] = None) -> List["FileInfo"]:
        """
        フィルタリング・ソートを適用したファイルリストを返す。
        引数を指定すると設定も更新される（指定なしは前回の設定を継続）。

        Args:
            filter_ext: フィルター拡張子（"all" or ".jpg"等）
            sort_by:    ソート基準（"name"/"ext"/"size"/"date"）
            sort_order: ソート順（"asc"/"desc"）
        Returns:
            フィルタリング・ソート済みのFileInfoリスト
        関連変数: _files, _filter_ext, _sort_by, _sort_order
        """
        if filter_ext is not None:
            self._filter_ext = filter_ext
        if sort_by is not None:
            self._sort_by = sort_by
        if sort_order is not None:
            self._sort_order = sort_order

        # フィルタリング
        if self._filter_ext == "all":
            files = list(self._files)
        else:
            files = [f for f in self._files if f.extension == self._filter_ext]

        # ソートキーの定義
        sort_keys = {
            "name": lambda f: f.name.lower(),
            "ext":  lambda f: (f.extension.lower(), f.name.lower()),
            "size": lambda f: f.size,
            "date": lambda f: f.modified_time,
        }
        key_func = sort_keys.get(self._sort_by, sort_keys["name"])
        reverse = (self._sort_order == "desc")

        return sorted(files, key=key_func, reverse=reverse)

    def get_extensions(self) -> List[str]:
        """
        スキャン済みファイルに含まれる拡張子の一覧を返す（重複なし・昇順）。
        フィルタードロップダウンの選択肢生成に使用する。

        Returns:
            拡張子のリスト（例: [".jpg", ".png", ".txt"]）
        関連変数: _files
        """
        return sorted(set(f.extension for f in self._files if f.extension))

    def rename_file(self, file_info: "FileInfo", new_name: str) -> tuple:
        """
        ファイルを実際にリネームし、FileInfoオブジェクトも更新する。

        Args:
            file_info: リネーム対象のFileInfoオブジェクト
            new_name:  新しいファイル名（拡張子含む）
        Returns:
            (success: bool, error_message: str)
        関連変数: folder_path, _files
        """
        if not self.folder_path:
            return False, "フォルダが選択されていません"

        new_name = new_name.strip()
        if not new_name:
            return False, "ファイル名が空です"

        # Windowsで使用できない文字のチェック
        invalid_chars = r'\/:*?"<>|'
        for ch in invalid_chars:
            if ch in new_name:
                return False, f"使用できない文字が含まれています: 「{ch}」"

        old_path = file_info.path
        new_path = self.folder_path / new_name

        if new_name == file_info.name:
            return False, "ファイル名が変更されていません"

        if new_path.exists():
            return False, f"同名のファイルが既に存在します: {new_name}"

        try:
            old_path.rename(new_path)
            # FileInfoオブジェクトをリネーム後の情報で更新
            stat = new_path.stat()
            file_info.path = new_path
            file_info.name = new_name
            file_info.extension = new_path.suffix.lower()
            file_info.is_image = (file_info.extension in IMAGE_EXTENSIONS)
            file_info.size = stat.st_size
            file_info.modified_time = stat.st_mtime
            return True, ""
        except OSError as e:
            return False, str(e)

    def reload(self) -> List["FileInfo"]:
        """
        現在のフォルダを再スキャンしてリストを更新する。

        Returns:
            更新されたFileInfoリスト
        関連変数: folder_path
        関連関数: load_folder()
        """
        if self.folder_path:
            return self.load_folder(str(self.folder_path))
        return []

    def get_file_count(self) -> int:
        """
        スキャン済みファイルの総数を返す（フィルター前）。

        Returns:
            ファイル総数
        関連変数: _files
        """
        return len(self._files)
