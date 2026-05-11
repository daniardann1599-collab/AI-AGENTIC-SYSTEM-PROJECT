APP_STYLESHEET = """
QMainWindow, QWidget {
    background: #0f1117;
    color: #e6edf3;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 13px;
}

QFrame#Panel {
    background: #151922;
    border: 1px solid #252b38;
    border-radius: 8px;
}

QLabel#PanelTitle {
    color: #f0f6fc;
    font-size: 13px;
    font-weight: 650;
}

QLabel#MutedLabel {
    color: #8b949e;
}

QLabel#StatusPill {
    background: #1f6feb;
    border-radius: 8px;
    color: #ffffff;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 8px;
}

QLineEdit {
    background: #0d1117;
    border: 1px solid #30363d;
    border-radius: 7px;
    color: #f0f6fc;
    padding: 9px 10px;
    selection-background-color: #1f6feb;
}

QLineEdit:focus {
    border: 1px solid #58a6ff;
}

QPushButton {
    background: #238636;
    border: 1px solid #2ea043;
    border-radius: 7px;
    color: #ffffff;
    font-weight: 650;
    padding: 8px 14px;
}

QPushButton:hover {
    background: #2ea043;
}

QPushButton:disabled {
    background: #30363d;
    border-color: #30363d;
    color: #8b949e;
}

QPlainTextEdit, QTextBrowser, QListWidget, QTableWidget {
    background: #0d1117;
    border: 1px solid #252b38;
    border-radius: 7px;
    color: #d0d7de;
    selection-background-color: #1f6feb;
}

QHeaderView::section {
    background: #161b22;
    border: 0;
    border-right: 1px solid #30363d;
    color: #8b949e;
    font-weight: 600;
    padding: 6px;
}

QSplitter::handle {
    background: #0f1117;
}

QStatusBar {
    background: #0d1117;
    border-top: 1px solid #252b38;
    color: #8b949e;
}

QScrollBar:vertical {
    background: #0d1117;
    width: 10px;
}

QScrollBar::handle:vertical {
    background: #30363d;
    border-radius: 5px;
}
"""
