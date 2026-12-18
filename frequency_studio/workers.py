from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from .audio_engine import ConversionCancelled, ConversionSettings, analyze_audio, retune_audio_file

logger = logging.getLogger("frequency_studio.workers")


class AnalysisWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)
    done = Signal()

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path

    @Slot()
    def run(self) -> None:
        try:
            result = analyze_audio(self.path)
            self.finished.emit(result)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Audio analysis failed for %s", self.path)
            self.failed.emit(str(exc))
        finally:
            self.done.emit()


class ConversionWorker(QObject):
    file_started = Signal(int, str)
    file_progress = Signal(int, int, str)
    file_finished = Signal(int, str)
    file_failed = Signal(int, str)
    batch_finished = Signal(bool, int, int)

    def __init__(self, files: list[Path], settings: ConversionSettings) -> None:
        super().__init__()
        self.files = files
        self.settings = settings
        self._cancelled = False

    @Slot()
    def cancel(self) -> None:
        self._cancelled = True

    def is_cancelled(self) -> bool:
        return self._cancelled

    @Slot()
    def run(self) -> None:
        completed = 0
        failed = 0
        for index, path in enumerate(self.files):
            if self._cancelled:
                break
            self.file_started.emit(index, path.name)
            try:
                output = retune_audio_file(
                    path,
                    self.settings,
                    progress=lambda percent, text, i=index: self.file_progress.emit(i, percent, text),
                    is_cancelled=self.is_cancelled,
                )
                completed += 1
                self.file_finished.emit(index, str(output))
            except ConversionCancelled:
                self._cancelled = True
                break
            except Exception as exc:  # noqa: BLE001
                logger.exception("Audio conversion failed for %s", path)
                failed += 1
                self.file_failed.emit(index, str(exc))
        self.batch_finished.emit(self._cancelled, completed, failed)
