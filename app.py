from __future__ import annotations

import ctypes
import os
import sys
import traceback
from pathlib import Path


def _native_error(title: str, message: str) -> None:
    if os.name == "nt":
        try:
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
            return
        except Exception:
            pass
    print(f"{title}: {message}", file=sys.stderr)


def _run() -> int:
    # Keep numerical backends conservative on end-user PCs.
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")

    from frequency_studio.logging_utils import configure_logging, write_fatal_error

    log_path = configure_logging()

    from PySide6.QtCore import Qt
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    from frequency_studio.main_window import MainWindow
    from frequency_studio.styles import APP_STYLESHEET

    app = QApplication(sys.argv)
    app.setApplicationName("Iron Crow Music Frequency Studio")
    app.setOrganizationName("Iron Crow")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    def exception_hook(exc_type, exc, tb) -> None:
        error_path = write_fatal_error(exc_type, exc, tb)
        QMessageBox.critical(
            None,
            "خطای غیرمنتظره",
            "یک خطای غیرمنتظره رخ داد. جزئیات خطا ثبت شد.\n\n"
            f"گزارش اصلی:\n{log_path}\n\nآخرین خطا:\n{error_path}\n\n{exc}",
        )

    sys.excepthook = exception_hook

    icon_path = Path(__file__).parent / "frequency_studio" / "assets" / "app_icon.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()
    return app.exec()


def main() -> int:
    try:
        return _run()
    except Exception as exc:  # noqa: BLE001
        try:
            from frequency_studio.logging_utils import configure_logging, write_fatal_error

            configure_logging()
            error_path = write_fatal_error(type(exc), exc, exc.__traceback__)
            details = f"{exc}\n\nگزارش خطا:\n{error_path}"
        except Exception:
            details = f"{exc}\n\n{traceback.format_exc()}"
        _native_error("Music Frequency Studio - Startup Error", details)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
