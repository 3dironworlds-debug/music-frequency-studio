from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import soundfile as sf
from PySide6.QtWidgets import QApplication, QMessageBox

from frequency_studio.audio_engine import analyze_audio
from frequency_studio.main_window import MainWindow


def wait_until(app: QApplication, predicate, timeout: float, label: str) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return
        time.sleep(0.02)
    raise TimeoutError(f"Timeout while waiting for {label}")


def main() -> int:
    # Prevent modal dialogs from blocking the headless test.
    QMessageBox.information = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    QMessageBox.warning = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    QMessageBox.critical = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.Ok)

    app = QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory(prefix="freqstudio_ui_test_") as temp_name:
        root = Path(temp_name)
        sample_rate = 44_100
        timeline = np.arange(sample_rate, dtype=np.float64) / sample_rate
        tone = (0.3 * np.sin(2 * np.pi * 440.0 * timeline)).astype(np.float32)
        source = root / "button_test_440.wav"
        sf.write(source, np.column_stack([tone, tone]), sample_rate, subtype="PCM_24")

        window = MainWindow()
        window.output_edit.setText(str(root / "output"))
        window._add_paths([source])
        app.processEvents()

        assert window.add_files_button.isEnabled()
        assert window.analyze_button.isEnabled()
        assert window.convert_all_button.isEnabled()
        assert window.convert_selected_button.isEnabled()

        window.analyze_button.click()
        wait_until(app, lambda: window.analysis_thread is None, 30.0, "analysis thread")
        dominant = float(window.dominant_value.text().split()[0].replace(",", ""))
        assert abs(dominant - 440.0) < 3.0, dominant

        window.convert_all_button.click()
        wait_until(app, lambda: window.conversion_thread is None, 45.0, "conversion thread")
        outputs = list((root / "output").glob("*.wav"))
        assert outputs, "No converted output was created"
        converted = analyze_audio(outputs[0], max_seconds=2)
        assert abs(converted.dominant_frequency - 528.0) < 4.0, converted.dominant_frequency

        window.close()
        app.processEvents()

    print("UI BUTTON/THREAD TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
