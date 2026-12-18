APP_STYLESHEET = r"""
* {
    font-family: "Segoe UI", "Vazirmatn", "Tahoma";
    font-size: 10.5pt;
}
QMainWindow, QWidget#Root {
    background: #0B1020;
    color: #EAF0FF;
}
QWidget#Header {
    background: transparent;
}
QLabel#Title {
    font-size: 24pt;
    font-weight: 800;
    color: #FFFFFF;
}
QLabel#Subtitle {
    font-size: 10pt;
    color: #94A3C7;
}
QFrame#Card {
    background: #121A2E;
    border: 1px solid #23304D;
    border-radius: 18px;
}
QFrame#HeroCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #18264A, stop:1 #10172A);
    border: 1px solid #334774;
    border-radius: 22px;
}
QLabel#CardTitle {
    font-size: 12pt;
    font-weight: 700;
    color: #F8FAFF;
}
QLabel#MetricValue {
    font-size: 18pt;
    font-weight: 800;
    color: #8BE9FD;
}
QLabel#MetricCaption, QLabel#Muted {
    color: #8F9DBB;
}
QPushButton {
    background: #1B2742;
    color: #EFF4FF;
    border: 1px solid #334566;
    border-radius: 11px;
    padding: 9px 14px;
    font-weight: 650;
}
QPushButton:hover {
    background: #243454;
    border-color: #5B76A7;
}
QPushButton:pressed {
    background: #162038;
}
QPushButton:disabled {
    color: #68738D;
    background: #131B2C;
    border-color: #242E43;
}
QPushButton#PrimaryButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6D5DFB, stop:1 #3AA8FF);
    border: 0;
    color: white;
    padding: 11px 18px;
}
QPushButton#PrimaryButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7D70FF, stop:1 #55B6FF);
}
QPushButton#DangerButton {
    background: #3A1D2A;
    border-color: #693047;
    color: #FFB4C7;
}
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
    background: #0C1425;
    color: #EEF3FF;
    border: 1px solid #2B3A59;
    border-radius: 10px;
    padding: 8px 10px;
    min-height: 20px;
    selection-background-color: #6757E8;
}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border: 1px solid #6F7EFF;
}
QComboBox::drop-down {
    border: none;
    width: 28px;
}
QComboBox QAbstractItemView {
    background: #10182A;
    color: #EEF3FF;
    border: 1px solid #30405F;
    selection-background-color: #2C3D64;
    padding: 5px;
}
QTableWidget {
    background: #0D1526;
    alternate-background-color: #111B30;
    color: #EAF0FF;
    border: 1px solid #253451;
    border-radius: 12px;
    gridline-color: #202D47;
    selection-background-color: #263C6B;
    selection-color: white;
}
QTableWidget::item {
    padding: 7px;
    border: none;
}
QHeaderView::section {
    background: #16213A;
    color: #AFC0E4;
    padding: 9px;
    border: none;
    border-bottom: 1px solid #2B3957;
    font-weight: 700;
}
QProgressBar {
    background: #0B1221;
    border: 1px solid #273650;
    border-radius: 8px;
    color: white;
    text-align: center;
    min-height: 15px;
}
QProgressBar::chunk {
    border-radius: 7px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #705CF6, stop:1 #39B8F2);
}
QPlainTextEdit {
    background: #09101D;
    color: #AFC2E9;
    border: 1px solid #24324C;
    border-radius: 10px;
    padding: 8px;
}
QCheckBox {
    spacing: 8px;
    color: #DCE6FF;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #435372;
    background: #0C1425;
}
QCheckBox::indicator:checked {
    background: #6B5DF4;
    border-color: #8378FF;
}
QScrollBar:vertical {
    background: transparent;
    width: 11px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #354666;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QToolTip {
    background: #17213A;
    color: white;
    border: 1px solid #455777;
    padding: 5px;
}
"""
