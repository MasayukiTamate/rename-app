"""
リネームパネルモジュール
役割: 手動リネーム入力と一括操作（プレフィックス/サフィックス追加、連番付け、
      文字列置換）のUIを提供する。実際のリネーム実行はシグナルで MainWindow に委譲する。
関連クラス: RenamePanel（QWidget継承）
"""

from typing import List, Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QGroupBox, QSpinBox, QCheckBox, QComboBox,
    QTabWidget
)
from PyQt6.QtCore import pyqtSignal

from core.file_manager import FileInfo
from core.rename_operations import (
    PrefixSuffixOperation, SequentialOperation, ReplaceOperation, RenamePreview
)


class RenamePanel(QWidget):
    """
    リネーム操作UIを提供するパネルクラス。
    手動リネーム（シングルファイル）と一括操作（複数ファイル）の両方を担当する。
    実際のリネーム実行は MainWindow に委譲（シグナル経由）。

    シグナル:
        manual_rename_requested  - (FileInfo, str) 手動リネーム要求
        batch_preview_requested  - (list) 一括プレビュー要求
    関連変数:
        _selected_file - 現在手動リネーム対象として選択中のファイル
        _target_files  - 一括操作の対象ファイルリスト（チェック済みまたは全ファイル）
    関連関数: set_selected_file(), set_target_files(), load_settings(), get_batch_settings()
    """

    # シグナル定義
    manual_rename_requested = pyqtSignal(object, str)  # (FileInfo, 新ファイル名)
    batch_preview_requested = pyqtSignal(list)          # List[RenamePreview]

    def __init__(self, parent=None):
        """
        初期化。

        Args:
            parent: 親ウィジェット
        関連変数: _selected_file, _target_files
        関連関数: _setup_ui()
        """
        super().__init__(parent)
        self._selected_file: Optional[FileInfo] = None  # 選択中のファイル
        self._target_files: List[FileInfo] = []          # 一括操作対象ファイルリスト
        self._setup_ui()

    def _setup_ui(self) -> None:
        """
        パネル全体のUIを構築する。
        「手動リネーム」グループと「一括操作」グループを縦に並べる。
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        layout.addWidget(self._create_manual_group())
        layout.addWidget(self._create_batch_group())
        layout.addStretch()

    def _create_manual_group(self) -> QGroupBox:
        """
        手動リネームグループボックスを作成する。
        選択ファイル表示 + 新名前入力フィールド + 適用ボタンを配置する。

        Returns:
            手動リネームグループボックス
        関連変数: _selected_label, _name_input
        関連関数: _apply_manual_rename()
        """
        group = QGroupBox("✏️ 手動リネーム")
        group.setObjectName("manualGroup")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        # 選択中ファイル名の表示ラベル
        self._selected_label = QLabel("ファイルを選択してください")
        self._selected_label.setObjectName("selectedLabel")
        self._selected_label.setWordWrap(True)

        # 新ファイル名入力 + 適用ボタン
        input_row = QHBoxLayout()
        self._name_input = QLineEdit()
        self._name_input.setObjectName("nameInput")
        self._name_input.setPlaceholderText("新しいファイル名を入力… Enterで適用")
        self._name_input.setEnabled(False)
        self._name_input.returnPressed.connect(self._apply_manual_rename)

        rename_btn = QPushButton("✅ 適用")
        rename_btn.setObjectName("renameBtn")
        rename_btn.setFixedWidth(80)
        rename_btn.setEnabled(False)
        rename_btn.setToolTip("Enterキーでも適用できます")
        rename_btn.clicked.connect(self._apply_manual_rename)
        self._rename_btn = rename_btn  # 有効/無効切り替え用に保持

        input_row.addWidget(self._name_input)
        input_row.addWidget(rename_btn)

        layout.addWidget(self._selected_label)
        layout.addLayout(input_row)
        return group

    def _create_batch_group(self) -> QGroupBox:
        """
        一括操作グループボックスを作成する（タブ形式）。
        「前後に追加」「連番」「置換」の3タブを配置する。

        Returns:
            一括操作グループボックス
        関連関数: _create_prefix_tab(), _create_sequential_tab(), _create_replace_tab()
        """
        group = QGroupBox("🔧 一括操作（チェック済みファイルに適用）")
        group.setObjectName("batchGroup")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        # タブウィジェット
        self._tabs = QTabWidget()
        self._tabs.setObjectName("batchTabs")
        self._tabs.addTab(self._create_prefix_tab(), "📎 前後に追加")
        self._tabs.addTab(self._create_sequential_tab(), "🔢 連番")
        self._tabs.addTab(self._create_replace_tab(), "🔄 置換")

        # プレビューボタン
        preview_btn = QPushButton("👁 プレビュー確認 & 適用")
        preview_btn.setObjectName("previewBtn")
        preview_btn.setToolTip("変更内容を確認してから適用します")
        preview_btn.clicked.connect(self._request_batch_preview)

        layout.addWidget(self._tabs)
        layout.addWidget(preview_btn)
        return group

    def _create_prefix_tab(self) -> QWidget:
        """
        「前後に追加」タブのUIを作成する。
        プレフィックスとサフィックスを入力するフィールドを提供する。

        Returns:
            タブコンテンツウィジェット
        関連変数: _prefix_input, _suffix_input
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        layout.setContentsMargins(4, 8, 4, 4)

        # プレフィックス入力
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("プレフィックス:"))
        self._prefix_input = QLineEdit()
        self._prefix_input.setObjectName("prefixInput")
        self._prefix_input.setPlaceholderText("例: 2024_")
        row1.addWidget(self._prefix_input)

        # サフィックス入力（拡張子の前に挿入）
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("サフィックス:  "))
        self._suffix_input = QLineEdit()
        self._suffix_input.setObjectName("suffixInput")
        self._suffix_input.setPlaceholderText("例: _final（拡張子の前に追加）")
        row2.addWidget(self._suffix_input)

        layout.addLayout(row1)
        layout.addLayout(row2)
        layout.addStretch()
        return widget

    def _create_sequential_tab(self) -> QWidget:
        """
        「連番」タブのUIを作成する。
        開始番号・桁数・区切り文字・位置・固定名などを設定できる。

        Returns:
            タブコンテンツウィジェット
        関連変数: _seq_start, _seq_digits, _seq_sep, _seq_pos, _seq_fixed
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        layout.setContentsMargins(4, 8, 4, 4)

        # 開始番号
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("開始番号:"))
        self._seq_start = QSpinBox()
        self._seq_start.setObjectName("seqStart")
        self._seq_start.setRange(0, 99999)
        self._seq_start.setValue(1)
        row1.addWidget(self._seq_start)
        row1.addStretch()

        # 桁数
        row1.addWidget(QLabel("桁数:"))
        self._seq_digits = QSpinBox()
        self._seq_digits.setObjectName("seqDigits")
        self._seq_digits.setRange(1, 8)
        self._seq_digits.setValue(3)
        row1.addWidget(self._seq_digits)

        # 区切り文字
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("区切り文字:"))
        self._seq_sep = QLineEdit()
        self._seq_sep.setObjectName("seqSep")
        self._seq_sep.setText("_")
        self._seq_sep.setMaxLength(5)
        self._seq_sep.setFixedWidth(60)
        row2.addWidget(self._seq_sep)
        row2.addStretch()

        # 連番の位置
        row2.addWidget(QLabel("位置:"))
        self._seq_pos = QComboBox()
        self._seq_pos.setObjectName("seqPos")
        self._seq_pos.addItems(["後ろ（サフィックス）", "前（プレフィックス）"])
        row2.addWidget(self._seq_pos)

        # 固定名（オプション）
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("固定名:"))
        self._seq_fixed = QLineEdit()
        self._seq_fixed.setObjectName("seqFixed")
        self._seq_fixed.setPlaceholderText("空欄=元のファイル名を使用  例: photo")
        row3.addWidget(self._seq_fixed)

        layout.addLayout(row1)
        layout.addLayout(row2)
        layout.addLayout(row3)
        layout.addStretch()
        return widget

    def _create_replace_tab(self) -> QWidget:
        """
        「置換」タブのUIを作成する。
        検索文字列・置換文字列・オプション（大文字小文字区別・正規表現）を配置する。

        Returns:
            タブコンテンツウィジェット
        関連変数: _rep_from, _rep_to, _rep_case, _rep_regex
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        layout.setContentsMargins(4, 8, 4, 4)

        # 検索文字列
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("検索文字列:"))
        self._rep_from = QLineEdit()
        self._rep_from.setObjectName("replaceFrom")
        self._rep_from.setPlaceholderText("例: IMG_")
        row1.addWidget(self._rep_from)

        # 置換文字列
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("置換文字列:"))
        self._rep_to = QLineEdit()
        self._rep_to.setObjectName("replaceTo")
        self._rep_to.setPlaceholderText("例: photo_  （空欄=削除）")
        row2.addWidget(self._rep_to)

        # オプション
        self._rep_case = QCheckBox("大文字/小文字を区別する")
        self._rep_case.setObjectName("replaceCase")
        self._rep_regex = QCheckBox("正規表現を使用する")
        self._rep_regex.setObjectName("replaceRegex")

        layout.addLayout(row1)
        layout.addLayout(row2)
        layout.addWidget(self._rep_case)
        layout.addWidget(self._rep_regex)
        layout.addStretch()
        return widget

    # ────────────────────────── 公開メソッド ──────────────────────────

    def set_selected_file(self, file_info: Optional[FileInfo]) -> None:
        """
        手動リネーム対象のファイルを設定してUIを更新する。
        ファイルが選択されると入力フィールドが有効になり、現在のファイル名がセットされる。

        Args:
            file_info: 選択されたFileInfo オブジェクト（Noneで選択解除）
        関連変数: _selected_file, _selected_label, _name_input, _rename_btn
        """
        self._selected_file = file_info
        if file_info:
            self._selected_label.setText(f"📄 選択中: {file_info.name}")
            self._name_input.setText(file_info.name)
            self._name_input.setEnabled(True)
            self._rename_btn.setEnabled(True)
            self._name_input.selectAll()
            self._name_input.setFocus()
        else:
            self._selected_label.setText("ファイルを選択してください")
            self._name_input.clear()
            self._name_input.setEnabled(False)
            self._rename_btn.setEnabled(False)

    def set_target_files(self, files: List[FileInfo]) -> None:
        """
        一括操作の対象ファイルリストを設定する。
        チェック済みファイルがある場合はそれのみ、なければ全ファイルを対象にする。

        Args:
            files: 一括操作対象のFileInfoリスト
        関連変数: _target_files
        """
        self._target_files = files

    def load_settings(self, settings: dict) -> None:
        """
        設定ファイルの値をUIに反映する（起動時の設定復元）。

        Args:
            settings: ConfigManager.get_all() から取得した設定辞書
        関連変数: _prefix_input, _suffix_input, _seq_start, _seq_digits,
                  _seq_sep, _seq_pos, _seq_fixed, _rep_from, _rep_to,
                  _rep_case, _rep_regex
        """
        self._prefix_input.setText(settings.get("prefix_text", ""))
        self._suffix_input.setText(settings.get("suffix_text", ""))
        self._seq_start.setValue(settings.get("sequential_start", 1))
        self._seq_digits.setValue(settings.get("sequential_digits", 3))
        self._seq_sep.setText(settings.get("sequential_separator", "_"))
        self._seq_pos.setCurrentIndex(settings.get("sequential_position", 0))
        self._seq_fixed.setText(settings.get("sequential_fixed_name", ""))
        self._rep_from.setText(settings.get("replace_from", ""))
        self._rep_to.setText(settings.get("replace_to", ""))
        self._rep_case.setChecked(settings.get("replace_case_sensitive", False))
        self._rep_regex.setChecked(settings.get("replace_use_regex", False))

    def get_batch_settings(self) -> dict:
        """
        現在の一括操作設定を辞書として返す（設定ファイル保存用）。

        Returns:
            設定辞書（ConfigManager.set_many()に渡す形式）
        関連変数: _prefix_input, _suffix_input, _seq_start, _seq_digits,
                  _seq_sep, _seq_pos, _seq_fixed, _rep_from, _rep_to,
                  _rep_case, _rep_regex
        """
        return {
            "prefix_text": self._prefix_input.text(),
            "suffix_text": self._suffix_input.text(),
            "sequential_start": self._seq_start.value(),
            "sequential_digits": self._seq_digits.value(),
            "sequential_separator": self._seq_sep.text(),
            "sequential_position": self._seq_pos.currentIndex(),
            "sequential_fixed_name": self._seq_fixed.text(),
            "replace_from": self._rep_from.text(),
            "replace_to": self._rep_to.text(),
            "replace_case_sensitive": self._rep_case.isChecked(),
            "replace_use_regex": self._rep_regex.isChecked(),
        }

    # ────────────────────────── プライベートスロット ──────────────────────────

    def _apply_manual_rename(self) -> None:
        """
        現在の入力内容で手動リネームシグナルを発火する。
        ファイルが選択されていない場合・名前が空の場合は何もしない。

        関連変数: _selected_file, _name_input
        シグナル: manual_rename_requested
        """
        if not self._selected_file:
            return
        new_name = self._name_input.text().strip()
        if new_name:
            self.manual_rename_requested.emit(self._selected_file, new_name)

    def _request_batch_preview(self) -> None:
        """
        現在のタブ設定に基づいて一括プレビューを生成し、シグナルで発火する。
        対象ファイルが空の場合は何もしない。

        関連変数: _target_files, _tabs
        シグナル: batch_preview_requested
        """
        if not self._target_files:
            return

        tab_index = self._tabs.currentIndex()
        previews = []

        if tab_index == 0:  # プレフィックス/サフィックス
            op = PrefixSuffixOperation(
                prefix=self._prefix_input.text(),
                suffix=self._suffix_input.text(),
            )
            previews = op.generate_preview(self._target_files)

        elif tab_index == 1:  # 連番
            position = "prefix" if self._seq_pos.currentIndex() == 1 else "suffix"
            op = SequentialOperation(
                start=self._seq_start.value(),
                digits=self._seq_digits.value(),
                separator=self._seq_sep.text() or "_",
                fixed_name=self._seq_fixed.text(),
                position=position,
            )
            previews = op.generate_preview(self._target_files)

        elif tab_index == 2:  # 置換
            op = ReplaceOperation(
                from_text=self._rep_from.text(),
                to_text=self._rep_to.text(),
                case_sensitive=self._rep_case.isChecked(),
                use_regex=self._rep_regex.isChecked(),
            )
            previews = op.generate_preview(self._target_files)

        if previews:
            self.batch_preview_requested.emit(previews)
