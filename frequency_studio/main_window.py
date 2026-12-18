from __future__ import annotations

import logging
import math
import os
from pathlib import Path

import pyqtgraph as pg
from PySide6.QtCore import QSettings, QThread, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QDragEnterEvent, QDropEvent, QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .audio_engine import (
    AudioAnalysis,
    ConversionSettings,
    SUPPORTED_INPUTS,
    discover_audio_files,
    ffmpeg_executable,
)
from .workers import AnalysisWorker, ConversionWorker


PRESETS = [174, 285, 396, 417, 432, 440, 444, 528, 639, 741, 852, 963]
logger = logging.getLogger("frequency_studio.main_window")


class MainWindow(QMainWindow):
    cancel_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("استودیو فرکانس موسیقی — Iron Crow")
        self.resize(1500, 920)
        self.setMinimumSize(1120, 720)
        self.setAcceptDrops(True)

        icon_path = Path(__file__).parent / "assets" / "app_icon.svg"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.settings = QSettings("Iron Crow", "Music Frequency Studio")
        self.files: list[Path] = []
        self.analysis_thread: QThread | None = None
        self.analysis_worker: AnalysisWorker | None = None
        self.conversion_thread: QThread | None = None
        self.conversion_worker: ConversionWorker | None = None
        self.active_batch_rows: list[int] = []
        self.batch_errors: list[str] = []

        self._build_ui()
        self._restore_settings()
        self._connect_signals()
        self._target_changed()
        self._refresh_controls()

    def _build_ui(self) -> None:
        root = QWidget(objectName="Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(22, 18, 22, 20)
        outer.setSpacing(14)

        outer.addWidget(self._build_header())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)
        splitter.addWidget(self._build_files_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setSizes([610, 860])
        outer.addWidget(splitter, 1)

        outer.addWidget(self._build_footer())

    def _build_header(self) -> QWidget:
        header = QWidget(objectName="Header")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(4, 0, 4, 0)

        text_layout = QVBoxLayout()
        title = QLabel("استودیو فرکانس موسیقی", objectName="Title")
        subtitle = QLabel(
            "تحلیل موج و طیف • تغییر کوک مرجع با حفظ مدت‌زمان • پردازش تکی و گروهی",
            objectName="Subtitle",
        )
        text_layout.addWidget(title)
        text_layout.addWidget(subtitle)
        layout.addLayout(text_layout)
        layout.addStretch(1)

        badge = QLabel("IRON CROW  •  v1.1")
        badge.setStyleSheet(
            "background:#182444;border:1px solid #3A4D7A;border-radius:12px;"
            "padding:8px 13px;color:#AFCBFF;font-weight:700;"
        )
        layout.addWidget(badge)
        return header

    def _card(self, title_text: str, object_name: str = "Card") -> tuple[QFrame, QVBoxLayout]:
        frame = QFrame(objectName=object_name)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 15, 16, 16)
        layout.setSpacing(11)
        if title_text:
            title = QLabel(title_text, objectName="CardTitle")
            layout.addWidget(title)
        return frame, layout

    def _build_files_panel(self) -> QWidget:
        panel, layout = self._card("فایل‌های موسیقی")

        action_row = QHBoxLayout()
        self.add_files_button = QPushButton("＋ افزودن فایل")
        self.add_folder_button = QPushButton("▣ افزودن پوشه")
        self.remove_button = QPushButton("حذف انتخاب‌شده", objectName="DangerButton")
        action_row.addWidget(self.add_files_button)
        action_row.addWidget(self.add_folder_button)
        action_row.addWidget(self.remove_button)
        layout.addLayout(action_row)

        hint = QLabel(
            "فایل‌ها را می‌توانید با Drag & Drop نیز به این بخش بیندازید. فرمت‌های رایج WAV، MP3، FLAC، OGG، M4A و… پشتیبانی می‌شوند.",
            objectName="Muted",
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.file_table = QTableWidget(0, 4)
        self.file_table.setHorizontalHeaderLabels(["نام فایل", "مسیر", "وضعیت", "پیشرفت"])
        self.file_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.file_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.file_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.file_table.setAlternatingRowColors(True)
        self.file_table.verticalHeader().setVisible(False)
        header = self.file_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.file_table.setColumnWidth(3, 130)
        layout.addWidget(self.file_table, 1)

        bottom_row = QHBoxLayout()
        self.clear_button = QPushButton("پاک‌کردن فهرست")
        self.analyze_button = QPushButton("تحلیل فایل انتخاب‌شده")
        bottom_row.addWidget(self.clear_button)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.analyze_button)
        layout.addLayout(bottom_row)
        return panel

    def _build_right_panel(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        layout.addWidget(self._build_tuning_card())
        layout.addWidget(self._build_analysis_card(), 1)
        layout.addWidget(self._build_output_card())
        return container

    def _build_tuning_card(self) -> QWidget:
        card, layout = self._card("تنظیم کوک و فرکانس مقصد", "HeroCard")
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)

        source_label = QLabel("فرکانس مرجع مبدأ (Hz)")
        self.source_spin = QDoubleSpinBox()
        self.source_spin.setRange(100.0, 1000.0)
        self.source_spin.setDecimals(2)
        self.source_spin.setValue(440.0)
        self.source_spin.setSuffix(" Hz")

        target_label = QLabel("فرکانس مرجع مقصد")
        self.target_combo = QComboBox()
        for value in PRESETS:
            self.target_combo.addItem(f"{value} Hz", float(value))
        self.target_combo.addItem("مقدار سفارشی…", None)
        self.target_combo.setCurrentIndex(PRESETS.index(528))

        self.custom_target_spin = QDoubleSpinBox()
        self.custom_target_spin.setRange(20.0, 20_000.0)
        self.custom_target_spin.setDecimals(2)
        self.custom_target_spin.setValue(528.0)
        self.custom_target_spin.setSuffix(" Hz")
        self.custom_target_spin.setVisible(False)

        grid.addWidget(source_label, 0, 0)
        grid.addWidget(self.source_spin, 1, 0)
        grid.addWidget(target_label, 0, 1)
        grid.addWidget(self.target_combo, 1, 1)
        grid.addWidget(self.custom_target_spin, 1, 2)

        self.shift_label = QLabel()
        self.shift_label.setStyleSheet(
            "background:#0E1830;border:1px solid #344A79;border-radius:11px;"
            "padding:10px;color:#C9D8FF;font-weight:700;"
        )
        grid.addWidget(self.shift_label, 2, 0, 1, 3)
        layout.addLayout(grid)

        note = QLabel(
            "این تبدیل تمام مؤلفه‌های فرکانسی را با نسبت مقصد/مبدأ جابه‌جا می‌کند، ولی طول و تمپوی فایل را ثابت نگه می‌دارد. "
            "«تبدیل به 528 Hz» یعنی تغییر کوک مرجع، نه تبدیل کل موسیقی به یک موج 528 هرتزی.",
            objectName="Muted",
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        self._update_shift_label()
        return card

    def _build_analysis_card(self) -> QWidget:
        card, layout = self._card("تحلیل فرکانسی")

        metrics = QHBoxLayout()
        self.dominant_value = self._metric(metrics, "—", "فرکانس غالب")
        self.centroid_value = self._metric(metrics, "—", "مرکز طیفی")
        self.duration_value = self._metric(metrics, "—", "مدت")
        self.sample_rate_value = self._metric(metrics, "—", "نرخ نمونه‌برداری")
        layout.addLayout(metrics)

        plots = QSplitter(Qt.Orientation.Vertical)
        plots.setChildrenCollapsible(False)
        plots.setHandleWidth(6)

        self.wave_plot = pg.PlotWidget()
        self.wave_plot.setBackground("#0A1120")
        self.wave_plot.showGrid(x=True, y=True, alpha=0.18)
        self.wave_plot.setLabel("bottom", "Time", units="s")
        self.wave_plot.setLabel("left", "Amplitude")
        self.wave_plot.setMouseEnabled(x=True, y=True)

        self.spectrum_plot = pg.PlotWidget()
        self.spectrum_plot.setBackground("#0A1120")
        self.spectrum_plot.showGrid(x=True, y=True, alpha=0.18)
        self.spectrum_plot.setLabel("bottom", "Frequency", units="Hz")
        self.spectrum_plot.setLabel("left", "Level", units="dB")
        self.spectrum_plot.setMouseEnabled(x=True, y=True)

        plots.addWidget(self.wave_plot)
        plots.addWidget(self.spectrum_plot)
        plots.setSizes([220, 250])
        layout.addWidget(plots, 1)

        self.peaks_label = QLabel("قله‌های طیف: —", objectName="Muted")
        self.peaks_label.setWordWrap(True)
        layout.addWidget(self.peaks_label)
        return card

    def _metric(self, parent: QHBoxLayout, value: str, caption: str) -> QLabel:
        box = QFrame()
        box.setStyleSheet("background:#0D1628;border:1px solid #243554;border-radius:12px;")
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(12, 8, 12, 8)
        value_label = QLabel(value, objectName="MetricValue")
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caption_label = QLabel(caption, objectName="MetricCaption")
        caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box_layout.addWidget(value_label)
        box_layout.addWidget(caption_label)
        parent.addWidget(box, 1)
        return value_label

    def _build_output_card(self) -> QWidget:
        card, layout = self._card("خروجی و پردازش")
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        grid.addWidget(QLabel("پوشه خروجی"), 0, 0)
        self.output_edit = QLineEdit()
        self.output_browse_button = QPushButton("انتخاب…")
        self.open_output_button = QPushButton("بازکردن پوشه")
        grid.addWidget(self.output_edit, 1, 0, 1, 3)
        grid.addWidget(self.output_browse_button, 1, 3)
        grid.addWidget(self.open_output_button, 1, 4)

        grid.addWidget(QLabel("فرمت خروجی"), 2, 0)
        self.format_combo = QComboBox()
        self.format_combo.addItem("همانند فایل ورودی", "same")
        self.format_combo.addItem("WAV 24-bit — کمترین افت", "wav")
        self.format_combo.addItem("FLAC — بدون اتلاف", "flac")
        self.format_combo.addItem("MP3 320 kbps", "mp3")
        self.format_combo.addItem("OGG با کیفیت بالا", "ogg")
        self.format_combo.addItem("M4A / AAC 320 kbps", "m4a")
        grid.addWidget(self.format_combo, 3, 0, 1, 2)

        self.suffix_checkbox = QCheckBox("افزودن فرکانس مبدأ و مقصد به نام فایل")
        self.suffix_checkbox.setChecked(True)
        grid.addWidget(self.suffix_checkbox, 3, 2, 1, 3)
        layout.addLayout(grid)

        controls = QHBoxLayout()
        self.convert_selected_button = QPushButton("تبدیل انتخاب‌شده")
        self.convert_all_button = QPushButton("تبدیل همه فایل‌ها", objectName="PrimaryButton")
        self.cancel_button = QPushButton("توقف", objectName="DangerButton")
        self.cancel_button.setEnabled(False)
        controls.addWidget(self.convert_selected_button)
        controls.addWidget(self.convert_all_button)
        controls.addWidget(self.cancel_button)
        layout.addLayout(controls)

        self.total_progress = QProgressBar()
        self.total_progress.setRange(0, 100)
        self.total_progress.setValue(0)
        layout.addWidget(self.total_progress)
        return card

    def _build_footer(self) -> QWidget:
        footer = QWidget()
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(4, 0, 4, 0)
        self.status_label = QLabel("آماده", objectName="Muted")
        self.diagnostic_button = QPushButton("بررسی سلامت برنامه")
        self.file_count_label = QLabel("۰ فایل", objectName="Muted")
        layout.addWidget(self.status_label)
        layout.addStretch(1)
        layout.addWidget(self.diagnostic_button)
        layout.addWidget(self.file_count_label)
        return footer

    def _connect_signals(self) -> None:
        self.add_files_button.clicked.connect(self._choose_files)
        self.add_folder_button.clicked.connect(self._choose_folder)
        self.remove_button.clicked.connect(self._remove_selected)
        self.clear_button.clicked.connect(self._clear_files)
        self.analyze_button.clicked.connect(self._analyze_selected)
        self.output_browse_button.clicked.connect(self._choose_output_folder)
        self.open_output_button.clicked.connect(self._open_output_folder)
        self.target_combo.currentIndexChanged.connect(self._target_changed)
        self.source_spin.valueChanged.connect(self._update_shift_label)
        self.custom_target_spin.valueChanged.connect(self._update_shift_label)
        self.convert_selected_button.clicked.connect(self._convert_selected)
        self.convert_all_button.clicked.connect(self._convert_all)
        self.cancel_button.clicked.connect(self._cancel_conversion)
        self.file_table.itemSelectionChanged.connect(self._selection_changed)
        self.diagnostic_button.clicked.connect(self._run_diagnostics)

    def _restore_settings(self) -> None:
        default_output = str(Path.home() / "Music" / "FrequencyStudio_Output")
        self.output_edit.setText(self.settings.value("output_directory", default_output, type=str))
        self.source_spin.setValue(self.settings.value("source_reference", 440.0, type=float))
        target = self.settings.value("target_reference", 528.0, type=float)
        if int(target) in PRESETS and math.isclose(target, int(target)):
            self.target_combo.setCurrentIndex(PRESETS.index(int(target)))
        else:
            self.target_combo.setCurrentIndex(self.target_combo.count() - 1)
            self.custom_target_spin.setValue(target)
        format_value = self.settings.value("output_format", "same", type=str)
        format_index = self.format_combo.findData(format_value)
        if format_index >= 0:
            self.format_combo.setCurrentIndex(format_index)
        self.suffix_checkbox.setChecked(self.settings.value("filename_suffix", True, type=bool))

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._busy():
            QMessageBox.warning(
                self,
                "عملیات در حال اجرا",
                "تا پایان تحلیل صبر کنید یا در زمان تبدیل، ابتدا دکمه توقف را بزنید.",
            )
            event.ignore()
            return
        self.settings.setValue("output_directory", self.output_edit.text().strip())
        self.settings.setValue("source_reference", self.source_spin.value())
        self.settings.setValue("target_reference", self._target_value())
        self.settings.setValue("output_format", self.format_combo.currentData())
        self.settings.setValue("filename_suffix", self.suffix_checkbox.isChecked())
        event.accept()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # type: ignore[override]
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # type: ignore[override]
        collected: list[Path] = []
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.is_dir():
                collected.extend(discover_audio_files(path, recursive=False))
            elif path.suffix.lower() in SUPPORTED_INPUTS:
                collected.append(path)
        self._add_paths(collected)
        event.acceptProposedAction()

    def _choose_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "انتخاب موسیقی",
            str(Path.home() / "Music"),
            "Audio Files (*.wav *.mp3 *.flac *.ogg *.oga *.m4a *.aac *.wma *.aiff *.aif *.opus);;All Files (*)",
        )
        self._add_paths(Path(item) for item in files)

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "انتخاب پوشه موسیقی", str(Path.home() / "Music"))
        if not folder:
            return
        answer = QMessageBox.question(
            self,
            "جست‌وجوی زیرپوشه‌ها",
            "فایل‌های داخل زیرپوشه‌ها نیز اضافه شوند؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        self._add_paths(discover_audio_files(folder, recursive=answer == QMessageBox.StandardButton.Yes))

    def _add_paths(self, paths) -> None:
        existing = {path.resolve() for path in self.files}
        added = 0
        for path in paths:
            candidate = Path(path)
            try:
                resolved = candidate.resolve()
            except OSError:
                continue
            if not candidate.is_file() or candidate.suffix.lower() not in SUPPORTED_INPUTS or resolved in existing:
                continue
            existing.add(resolved)
            self.files.append(candidate)
            row = self.file_table.rowCount()
            self.file_table.insertRow(row)
            name_item = QTableWidgetItem(candidate.name)
            name_item.setData(Qt.ItemDataRole.UserRole, str(candidate))
            self.file_table.setItem(row, 0, name_item)
            self.file_table.setItem(row, 1, QTableWidgetItem(str(candidate.parent)))
            self.file_table.setItem(row, 2, QTableWidgetItem("آماده"))
            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setValue(0)
            progress.setFormat("%p%")
            self.file_table.setCellWidget(row, 3, progress)
            added += 1
        self._update_file_count()
        if added:
            self.status_label.setText(f"{added} فایل اضافه شد")
            if self.file_table.rowCount() and not self.file_table.selectionModel().hasSelection():
                self.file_table.selectRow(0)

    def _selected_rows(self) -> list[int]:
        return sorted({index.row() for index in self.file_table.selectionModel().selectedRows()})

    def _remove_selected(self) -> None:
        if self._busy():
            return
        for row in reversed(self._selected_rows()):
            self.file_table.removeRow(row)
            del self.files[row]
        self._update_file_count()

    def _clear_files(self) -> None:
        if self._busy():
            return
        self.files.clear()
        self.file_table.setRowCount(0)
        self._clear_analysis()
        self._update_file_count()
        self.status_label.setText("فهرست پاک شد")

    def _update_file_count(self) -> None:
        self.file_count_label.setText(f"{len(self.files)} فایل")
        self._refresh_controls()

    def _selection_changed(self) -> None:
        self._refresh_controls()

    def _target_changed(self) -> None:
        custom = self.target_combo.currentData() is None
        self.custom_target_spin.setVisible(custom)
        self._update_shift_label()

    def _target_value(self) -> float:
        data = self.target_combo.currentData()
        return self.custom_target_spin.value() if data is None else float(data)

    def _update_shift_label(self) -> None:
        source = self.source_spin.value()
        target = self._target_value()
        if source <= 0 or target <= 0:
            self.shift_label.setText("مقادیر فرکانس باید بیشتر از صفر باشند.")
            return
        ratio = target / source
        semitones = 12.0 * math.log2(ratio)
        cents = semitones * 100.0
        direction = "بالاتر" if semitones > 0 else "پایین‌تر" if semitones < 0 else "بدون تغییر"
        self.shift_label.setText(
            f"نسبت تبدیل: ×{ratio:.6f}  |  جابه‌جایی: {semitones:+.3f} نیم‌پرده ({cents:+.1f} سنت)  |  {direction}"
        )

    def _choose_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self,
            "انتخاب پوشه خروجی",
            self.output_edit.text().strip() or str(Path.home()),
        )
        if folder:
            self.output_edit.setText(folder)

    def _open_output_folder(self) -> None:
        output_text = self.output_edit.text().strip()
        if not output_text:
            QMessageBox.warning(self, "پوشه خروجی", "ابتدا پوشه خروجی را مشخص کنید.")
            return
        try:
            path = Path(output_text)
            path.mkdir(parents=True, exist_ok=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                raise RuntimeError("ویندوز نتوانست پوشه را باز کند.")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Could not open output directory")
            QMessageBox.critical(self, "خطای پوشه خروجی", str(exc))

    def _analyze_selected(self) -> None:
        if self._busy():
            return
        rows = self._selected_rows()
        row = rows[0] if rows else (0 if self.files else -1)
        if row < 0:
            return
        path = self.files[row]
        self.status_label.setText(f"در حال تحلیل: {path.name}")

        thread = QThread(self)
        worker = AnalysisWorker(path)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._analysis_ready)
        worker.failed.connect(self._analysis_failed)
        worker.done.connect(thread.quit)
        worker.done.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._analysis_thread_finished)
        # Keep both Python wrappers alive until the worker has genuinely completed.
        self.analysis_thread = thread
        self.analysis_worker = worker
        self._refresh_controls()
        logger.info("Starting analysis: %s", path)
        thread.start()

    def _analysis_thread_finished(self) -> None:
        self.analysis_worker = None
        self.analysis_thread = None
        self._refresh_controls()

    def _analysis_ready(self, result: AudioAnalysis) -> None:
        self.dominant_value.setText(f"{result.dominant_frequency:,.1f} Hz")
        self.centroid_value.setText(f"{result.spectral_centroid:,.0f} Hz")
        minutes, seconds = divmod(result.duration_seconds, 60.0)
        self.duration_value.setText(f"{int(minutes):02d}:{seconds:04.1f}")
        self.sample_rate_value.setText(f"{result.sample_rate / 1000:.1f} kHz")

        self.wave_plot.clear()
        self.wave_plot.plot(
            result.waveform_time,
            result.waveform_amplitude,
            pen=pg.mkPen(QColor("#63C7FF"), width=1.1),
        )
        self.wave_plot.autoRange()

        self.spectrum_plot.clear()
        self.spectrum_plot.plot(
            result.spectrum_frequency,
            result.spectrum_db,
            pen=pg.mkPen(QColor("#A98BFF"), width=1.25),
        )
        self.spectrum_plot.setYRange(-100, 3)
        self.spectrum_plot.setXRange(0, min(10_000, float(result.spectrum_frequency[-1]) if result.spectrum_frequency.size else 10_000))

        if result.peak_frequencies:
            peaks = "  •  ".join(f"{frequency:,.1f} Hz ({level:.1f} dB)" for frequency, level in result.peak_frequencies[:8])
            self.peaks_label.setText(f"قله‌های طیف: {peaks}")
        else:
            self.peaks_label.setText("قله‌های طیف: مورد قابل‌نمایشی یافت نشد")
        self.status_label.setText("تحلیل کامل شد")
        logger.info("Analysis completed")

    def _analysis_failed(self, message: str) -> None:
        self.status_label.setText("خطا در تحلیل")
        logger.error("Analysis failed: %s", message)
        QMessageBox.critical(self, "خطای تحلیل", message)

    def _clear_analysis(self) -> None:
        for label in (self.dominant_value, self.centroid_value, self.duration_value, self.sample_rate_value):
            label.setText("—")
        self.wave_plot.clear()
        self.spectrum_plot.clear()
        self.peaks_label.setText("قله‌های طیف: —")

    def _conversion_settings(self) -> ConversionSettings | None:
        output_text = self.output_edit.text().strip()
        if not output_text:
            QMessageBox.warning(self, "پوشه خروجی", "پوشه خروجی را مشخص کنید.")
            return None
        source = self.source_spin.value()
        target = self._target_value()
        if source <= 0 or target <= 0:
            QMessageBox.warning(self, "فرکانس نامعتبر", "فرکانس مبدأ و مقصد باید بیشتر از صفر باشند.")
            return None
        return ConversionSettings(
            source_reference_hz=source,
            target_reference_hz=target,
            output_format=str(self.format_combo.currentData()),
            output_directory=Path(output_text),
            filename_suffix=self.suffix_checkbox.isChecked(),
        )

    def _convert_selected(self) -> None:
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "انتخاب فایل", "حداقل یک فایل را انتخاب کنید.")
            return
        self._start_conversion(rows)

    def _convert_all(self) -> None:
        if not self.files:
            QMessageBox.information(self, "فایل موسیقی", "ابتدا حداقل یک فایل موسیقی اضافه کنید.")
            return
        self._start_conversion(list(range(len(self.files))))

    def _start_conversion(self, rows: list[int]) -> None:
        if self._busy() or not rows:
            return
        settings = self._conversion_settings()
        if settings is None:
            return

        files = [self.files[row] for row in rows]
        self.active_batch_rows = rows
        self.batch_errors = []
        self.total_progress.setValue(0)
        self.status_label.setText(f"شروع پردازش {len(files)} فایل…")

        thread = QThread(self)
        worker = ConversionWorker(files, settings)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.file_started.connect(self._file_started)
        worker.file_progress.connect(self._file_progress)
        worker.file_finished.connect(self._file_finished)
        worker.file_failed.connect(self._file_failed)
        worker.batch_finished.connect(self._batch_finished)
        worker.batch_finished.connect(thread.quit)
        worker.batch_finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._conversion_thread_finished)
        self.cancel_requested.connect(worker.cancel, Qt.ConnectionType.DirectConnection)
        self.conversion_thread = thread
        self.conversion_worker = worker
        self._refresh_controls()
        logger.info("Starting conversion for %d file(s)", len(files))
        thread.start()

    def _conversion_thread_finished(self) -> None:
        self.conversion_worker = None
        self.conversion_thread = None
        self._refresh_controls()

    def _file_started(self, batch_index: int, name: str) -> None:
        row = self.active_batch_rows[batch_index]
        self.file_table.item(row, 2).setText("در حال پردازش")
        self.status_label.setText(f"در حال پردازش: {name}")

    def _file_progress(self, batch_index: int, percent: int, message: str) -> None:
        row = self.active_batch_rows[batch_index]
        progress = self.file_table.cellWidget(row, 3)
        if isinstance(progress, QProgressBar):
            progress.setValue(percent)
        total = ((batch_index + percent / 100.0) / max(1, len(self.active_batch_rows))) * 100.0
        self.total_progress.setValue(int(total))
        self.file_table.item(row, 2).setText(self._translate_stage(message))

    def _file_finished(self, batch_index: int, output_path: str) -> None:
        row = self.active_batch_rows[batch_index]
        self.file_table.item(row, 2).setText("تکمیل شد")
        progress = self.file_table.cellWidget(row, 3)
        if isinstance(progress, QProgressBar):
            progress.setValue(100)
        self.file_table.item(row, 2).setToolTip(output_path)

    def _file_failed(self, batch_index: int, message: str) -> None:
        row = self.active_batch_rows[batch_index]
        item = self.file_table.item(row, 2)
        item.setText("خطا")
        item.setToolTip(message)
        item.setForeground(QColor("#FF9DB5"))
        self.batch_errors.append(f"{self.files[row].name}: {message}")
        logger.error("Conversion failed for %s: %s", self.files[row], message)

    def _batch_finished(self, cancelled: bool, completed: int, failed: int) -> None:
        if cancelled:
            self.status_label.setText(f"پردازش متوقف شد — {completed} فایل تکمیل شد")
        else:
            self.total_progress.setValue(100)
            self.status_label.setText(f"پایان پردازش — موفق: {completed} | خطا: {failed}")
            if failed == 0:
                QMessageBox.information(
                    self,
                    "پردازش کامل شد",
                    f"تبدیل {completed} فایل با موفقیت انجام شد.\n\nخروجی:\n{self.output_edit.text().strip()}",
                )
            else:
                details = "\n\n".join(self.batch_errors[:8]) or "جزئیات بیشتری ثبت نشده است."
                QMessageBox.warning(
                    self,
                    "پایان پردازش",
                    f"موفق: {completed}\nخطا: {failed}\n\nجزئیات:\n{details}",
                )
        logger.info("Batch finished: cancelled=%s completed=%d failed=%d", cancelled, completed, failed)
        self.active_batch_rows = []
        self._refresh_controls()

    def _cancel_conversion(self) -> None:
        if self.conversion_worker:
            self.status_label.setText("درخواست توقف ارسال شد…")
            self.cancel_button.setEnabled(False)
            self.cancel_requested.emit()

    def _translate_stage(self, stage: str) -> str:
        if stage in {"Pitch shifting", "Pitch-shifting channel"} or stage.startswith("Pitch-shifting channel"):
            return "تغییر کوک و حفظ مدت"
        return {
            "Decoding audio": "رمزگشایی صدا",
            "Loading samples": "بارگذاری نمونه‌ها",
            "No pitch change": "بدون تغییر کوک",
            "Preparing output": "آماده‌سازی خروجی",
            "Encoding output": "کدگذاری خروجی",
            "Completed": "تکمیل شد",
        }.get(stage, stage)

    def _busy(self) -> bool:
        # References are assigned before QThread.start(), so rapid double-clicks cannot start another job.
        return self.analysis_thread is not None or self.conversion_thread is not None

    def _refresh_controls(self) -> None:
        busy = self._busy()
        has_files = bool(self.files)
        has_selection = bool(self._selected_rows())
        converting = self.conversion_thread is not None

        self.add_files_button.setEnabled(not busy)
        self.add_folder_button.setEnabled(not busy)
        self.clear_button.setEnabled(not busy and has_files)
        self.remove_button.setEnabled(not busy and has_selection)
        self.analyze_button.setEnabled(not busy and has_files)
        self.convert_selected_button.setEnabled(not busy and has_selection)
        self.convert_all_button.setEnabled(not busy and has_files)
        self.cancel_button.setEnabled(converting)
        self.source_spin.setEnabled(not busy)
        self.target_combo.setEnabled(not busy)
        self.custom_target_spin.setEnabled(not busy)
        self.output_edit.setEnabled(not busy)
        self.output_browse_button.setEnabled(not busy)
        self.open_output_button.setEnabled(not busy)
        self.format_combo.setEnabled(not busy)
        self.suffix_checkbox.setEnabled(not busy)
        self.diagnostic_button.setEnabled(not busy)

    def _run_diagnostics(self) -> None:
        try:
            executable = ffmpeg_executable()
            QMessageBox.information(
                self,
                "بررسی سلامت برنامه",
                "اتصال دکمه‌ها و موتور برنامه فعال است.\n\n"
                f"FFmpeg:\n{executable}\n\n"
                "برای آزمون کامل موتور صوت، فایل Full_Test.bat را اجرا کنید.",
            )
            self.status_label.setText("بررسی سلامت موفق بود")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Diagnostic check failed")
            QMessageBox.critical(self, "خطای بررسی سلامت", str(exc))
