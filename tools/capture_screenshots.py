import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QTimer
from frequency_studio.main_window import MainWindow
from frequency_studio.styles import APP_STYLESHEET
app = QApplication([])
app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
app.setStyle('Fusion')
app.setStyleSheet(APP_STYLESHEET)
w = MainWindow()
w.show()
def capture():
    path = Path(__file__).resolve().parents[1]/'screenshots'/'main-fa.png'
    path.parent.mkdir(exist_ok=True)
    app.exit(0 if w.grab().save(str(path)) else 1)
QTimer.singleShot(800, capture)
sys.exit(app.exec())
