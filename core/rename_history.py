"""
Undo履歴管理モジュール
役割: リネーム操作の履歴をスタック構造で管理し、元に戻す（Undo）機能を提供する。
関連クラス: RenameRecord（操作記録）, RenameHistory（履歴管理）
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class RenameRecord:
    """
    1回のリネーム操作の記録を保持するデータクラス。
    Undo実行時にnew_path → old_pathへ戻すために使用する。

    関連変数:
        old_path - リネーム前のファイルパス（Undo時の戻り先）
        new_path - リネーム後のファイルパス（Undo時の操作対象）
    """
    old_path: Path  # リネーム前パス
    new_path: Path  # リネーム後パス


class RenameHistory:
    """
    リネーム操作のUndo履歴をスタック構造で管理するクラス。
    上限件数を超えた場合は最も古い記録を削除する。

    関連変数:
        _history  - RenameRecordのスタックリスト（末尾が最新）
        _max_size - 最大保持件数
    関連関数: push(), undo(), can_undo(), clear(), count
    """

    def __init__(self, max_size: int = 100):
        """
        初期化。

        Args:
            max_size: 最大保持件数（超えた場合は古いものから削除）
        関連変数: _history, _max_size
        """
        self._history: List[RenameRecord] = []  # 履歴スタック（末尾=最新操作）
        self._max_size: int = max_size           # 最大保持件数

    def push(self, old_path: Path, new_path: Path) -> None:
        """
        リネーム操作を履歴に追加する。
        最大件数を超えた場合は最も古い記録を削除する。

        Args:
            old_path: リネーム前のパス
            new_path: リネーム後のパス
        関連変数: _history, _max_size
        """
        self._history.append(RenameRecord(old_path=old_path, new_path=new_path))
        if len(self._history) > self._max_size:
            self._history.pop(0)  # 最古の記録を削除

    def undo(self) -> Optional[Tuple[bool, str]]:
        """
        最後のリネーム操作を元に戻す。
        リネーム後のファイルをリネーム前の名前に戻す。

        Returns:
            (success: bool, message: str) のタプル。
            履歴が空の場合はNoneを返す。
        関連変数: _history
        """
        if not self._history:
            return None

        record = self._history.pop()  # 最新の記録を取得して削除

        # Undo対象ファイルの存在確認
        if not record.new_path.exists():
            return False, f"ファイルが見つかりません: {record.new_path.name}"

        # 戻り先の名前が既に存在しないか確認
        if record.old_path.exists():
            return False, f"元のファイル名が既に存在します: {record.old_path.name}"

        try:
            record.new_path.rename(record.old_path)
            return True, f"{record.new_path.name} → {record.old_path.name}"
        except OSError as e:
            return False, f"Undoエラー: {str(e)}"

    def can_undo(self) -> bool:
        """
        Undoが実行可能かどうかを返す。

        Returns:
            True: Undo可能（履歴あり）/ False: Undo不可（履歴なし）
        関連変数: _history
        """
        return len(self._history) > 0

    def peek(self) -> Optional[RenameRecord]:
        """
        最新の履歴を削除せずに参照する（確認用）。

        Returns:
            最新のRenameRecord、または履歴が空の場合はNone
        関連変数: _history
        """
        return self._history[-1] if self._history else None

    def clear(self) -> None:
        """
        全履歴をクリアする。
        新しいフォルダを開いた際などに呼び出す。

        関連変数: _history
        """
        self._history.clear()

    @property
    def count(self) -> int:
        """
        現在の履歴件数を返す。

        Returns:
            履歴件数
        関連変数: _history
        """
        return len(self._history)
