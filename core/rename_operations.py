"""
リネーム操作モジュール
役割: 様々なリネーム操作（プレフィックス/サフィックス追加、連番付け、文字列置換）を
      オブジェクト指向で提供する。各操作はプレビューを生成してから実行する設計。
関連クラス: RenamePreview, RenameOperation（基底）, PrefixSuffixOperation,
            SequentialOperation, ReplaceOperation
"""

import re
from dataclasses import dataclass
from typing import List

from core.file_manager import FileInfo


@dataclass
class RenamePreview:
    """
    リネーム操作1件のプレビュー情報を保持するデータクラス。
    PreviewDialogとMainWindowでの表示・実行に使用される。

    関連変数:
        file_info    - 対象ファイルのFileInfoオブジェクト
        old_name     - 変更前ファイル名
        new_name     - 変更後ファイル名
        has_conflict - 同名ファイルとの競合フラグ（Trueの場合適用をスキップ）
    """
    file_info: FileInfo   # 対象ファイル情報
    old_name: str         # 変更前ファイル名
    new_name: str         # 変更後ファイル名
    has_conflict: bool = False  # 競合フラグ


class RenameOperation:
    """
    リネーム操作の基底クラス。
    すべての具体的なリネーム操作クラスはこのクラスを継承する。

    関連関数: generate_preview(), _check_conflicts()
    """

    def generate_preview(self, files: List[FileInfo]) -> List[RenamePreview]:
        """
        リネームプレビューを生成する。サブクラスで必ずオーバーライドする。

        Args:
            files: 対象ファイルリスト
        Returns:
            RenamePreviewのリスト
        """
        raise NotImplementedError

    def _check_conflicts(self, previews: List[RenamePreview]) -> List[RenamePreview]:
        """
        プレビューリスト内の名前競合を検出してhas_conflictフラグを設定する。
        新名前が重複している場合は競合とみなす。

        Args:
            previews: RenamePreviewのリスト
        Returns:
            競合フラグ設定済みのRenamePreviewリスト
        関連変数: previews
        """
        new_names = [p.new_name for p in previews]
        for preview in previews:
            if new_names.count(preview.new_name) > 1:
                preview.has_conflict = True
        return previews


class PrefixSuffixOperation(RenameOperation):
    """
    ファイル名にプレフィックスまたはサフィックスを追加するリネーム操作クラス。
    サフィックスは拡張子の直前に挿入される。

    関連変数: prefix（追加するプレフィックス）, suffix（追加するサフィックス）
    関連関数: generate_preview()
    """

    def __init__(self, prefix: str = "", suffix: str = ""):
        """
        初期化。

        Args:
            prefix: ファイル名の先頭に追加する文字列
            suffix: 拡張子の直前（ファイル名の末尾）に追加する文字列
        関連変数: prefix, suffix
        """
        self.prefix = prefix  # プレフィックス文字列
        self.suffix = suffix  # サフィックス文字列（拡張子の前）

    def generate_preview(self, files: List[FileInfo]) -> List[RenamePreview]:
        """
        プレフィックス・サフィックス追加のプレビューを生成する。

        Args:
            files: 対象ファイルリスト
        Returns:
            RenamePreviewのリスト
        関連変数: prefix, suffix
        関連関数: _check_conflicts()
        """
        previews = []
        for f in files:
            stem = f.path.stem            # 拡張子なしのファイル名
            ext = f.extension             # 拡張子（".jpg"等）
            new_name = f"{self.prefix}{stem}{self.suffix}{ext}"
            previews.append(RenamePreview(
                file_info=f,
                old_name=f.name,
                new_name=new_name,
            ))
        return self._check_conflicts(previews)


class SequentialOperation(RenameOperation):
    """
    ファイル名に連番を付けるリネーム操作クラス。
    連番はプレフィックスまたはサフィックスとして付加できる。
    固定名が指定されている場合は固定名を使用し、なければ元のファイル名を維持する。

    関連変数: start（開始番号）, digits（桁数）, separator（区切り文字）,
              fixed_name（固定名）, position（連番位置）
    関連関数: generate_preview()
    """

    def __init__(self, start: int = 1, digits: int = 3, separator: str = "_",
                 fixed_name: str = "", position: str = "suffix"):
        """
        初期化。

        Args:
            start:       連番の開始番号
            digits:      桁数（ゼロ埋め）例: 3 → "001", "002"
            separator:   連番とファイル名の区切り文字
            fixed_name:  固定のファイル名（空の場合は元のファイル名を使用）
            position:    連番の位置（"suffix"=後ろ / "prefix"=前）
        関連変数: start, digits, separator, fixed_name, position
        """
        self.start = start          # 連番開始番号
        self.digits = digits        # 連番桁数
        self.separator = separator  # 区切り文字
        self.fixed_name = fixed_name  # 固定名（空=元ファイル名使用）
        self.position = position    # 連番位置

    def generate_preview(self, files: List[FileInfo]) -> List[RenamePreview]:
        """
        連番付けのプレビューを生成する。

        Args:
            files: 対象ファイルリスト
        Returns:
            RenamePreviewのリスト
        関連変数: start, digits, separator, fixed_name, position
        関連関数: _check_conflicts()
        """
        previews = []
        for i, f in enumerate(files):
            num_str = str(self.start + i).zfill(self.digits)  # ゼロ埋め連番
            ext = f.extension
            # 固定名が指定されていれば固定名を使用、なければ元のファイル名（stemのみ）
            base_name = self.fixed_name if self.fixed_name else f.path.stem

            if self.position == "prefix":
                new_stem = f"{num_str}{self.separator}{base_name}"
            else:  # suffix（デフォルト）
                new_stem = f"{base_name}{self.separator}{num_str}"

            new_name = f"{new_stem}{ext}"
            previews.append(RenamePreview(
                file_info=f,
                old_name=f.name,
                new_name=new_name,
            ))
        return self._check_conflicts(previews)


class ReplaceOperation(RenameOperation):
    """
    ファイル名内の文字列を置換するリネーム操作クラス。
    正規表現による置換にも対応する。

    関連変数: from_text（置換元）, to_text（置換先）,
              case_sensitive（大文字小文字区別）, use_regex（正規表現使用）
    関連関数: generate_preview()
    """

    def __init__(self, from_text: str, to_text: str,
                 case_sensitive: bool = False, use_regex: bool = False):
        """
        初期化。

        Args:
            from_text:      置換元の文字列（または正規表現パターン）
            to_text:        置換先の文字列
            case_sensitive: 大文字小文字を区別するか
            use_regex:      正規表現を使用するか
        関連変数: from_text, to_text, case_sensitive, use_regex
        """
        self.from_text = from_text            # 置換元テキスト
        self.to_text = to_text                # 置換先テキスト
        self.case_sensitive = case_sensitive  # 大文字小文字区別フラグ
        self.use_regex = use_regex            # 正規表現使用フラグ

    def generate_preview(self, files: List[FileInfo]) -> List[RenamePreview]:
        """
        文字列置換のプレビューを生成する。
        from_textが空の場合は空リストを返す。

        Args:
            files: 対象ファイルリスト
        Returns:
            RenamePreviewのリスト
        関連変数: from_text, to_text, case_sensitive, use_regex
        関連関数: _check_conflicts()
        """
        if not self.from_text:
            return []

        flags = 0 if self.case_sensitive else re.IGNORECASE
        previews = []

        for f in files:
            stem = f.path.stem  # 拡張子なしファイル名（置換対象は拡張子を除く）
            try:
                if self.use_regex:
                    new_stem = re.sub(self.from_text, self.to_text, stem, flags=flags)
                else:
                    # 通常文字列はエスケープして正規表現として扱う
                    pattern = re.escape(self.from_text)
                    new_stem = re.sub(pattern, self.to_text, stem, flags=flags)
            except re.error:
                new_stem = stem  # 正規表現エラーの場合は変更なし

            new_name = f"{new_stem}{f.extension}"
            previews.append(RenamePreview(
                file_info=f,
                old_name=f.name,
                new_name=new_name,
            ))
        return self._check_conflicts(previews)
