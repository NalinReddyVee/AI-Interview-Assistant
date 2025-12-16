import sys
import markdown
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton,
    QTextBrowser, QHBoxLayout, QSizeGrip
)
from PyQt5.QtCore import Qt, QPoint, pyqtSignal
from PyQt5.QtGui import QFont

class FloatingUI(QWidget):
    append_signal = pyqtSignal(str)  # Signal to pass text to UI

    def __init__(self, toggle_audio_callback=None, toggle_screen_callback=None):
        super().__init__()
        self.toggle_audio_callback = toggle_audio_callback
        self.toggle_screen_callback = toggle_screen_callback
        self.init_ui()
        self.append_signal.connect(self.handle_append)
        self.drag_position = QPoint()

    def handle_append(self, text):
        if text == "::start_response::":
            self.start_new_response()
        else:
            self.update_live_response(text)

    def init_ui(self):
        # Safe window flags
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(600, 350)

        # Style for outer widget
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(34, 34, 34, 240);  /* Higher alpha for better visibility */
                color: white;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # Main response box
        self.response_box = QTextBrowser()
        self.response_box.setFont(QFont("Segoe UI", 11))
        self.response_box.setOpenExternalLinks(True)
        self.response_box.setStyleSheet("""
            QTextBrowser {
                background-color: rgba(30, 30, 30, 240);
                color: #ffffff;
                border-radius: 6px;
                padding: 10px;
                font-size: 14px;
            }
            pre, code {
                background-color: #1e1e1e;
                color: #dcdcaa;
                font-family: Consolas, monospace;
                padding: 6px;
                border-radius: 4px;
                white-space: pre-wrap;
            }
            table {
                border-collapse: collapse;
                width: 100%;
            }
            table, th, td {
                border: 1px solid #aaa;
                padding: 5px;
            }
        """)
        layout.addWidget(self.response_box)

        # Buttons
        button_layout = QHBoxLayout()
        self.audio_button = QPushButton("🎙 Toggle Audio")
        self.screen_button = QPushButton("🖥 Toggle Screen Reader")
        self.close_button = QPushButton("❌ Close")

        for btn in (self.audio_button, self.screen_button, self.close_button):
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #444;
                    color: white;
                    border: none;
                    padding: 6px 12px;
                    border-radius: 5px;
                }
                QPushButton:hover {
                    background-color: #666;
                }
            """)

        self.audio_button.clicked.connect(self.toggle_audio_callback)
        self.screen_button.clicked.connect(self.toggle_screen_callback)
        self.close_button.clicked.connect(self.close)

        button_layout.addWidget(self.audio_button)
        button_layout.addWidget(self.screen_button)
        button_layout.addWidget(self.close_button)
        layout.addLayout(button_layout)

        # Resize grip
        size_grip_layout = QHBoxLayout()
        size_grip_layout.addStretch()
        self.size_grip = QSizeGrip(self)
        size_grip_layout.addWidget(self.size_grip, 0, Qt.AlignBottom | Qt.AlignRight)
        layout.addLayout(size_grip_layout)

    def start_new_response(self):
        """Start a new live stream area with header."""
        self.response_box.append("<b>🤖 AI Response:</b><br>")
        self.last_cursor = self.response_box.textCursor()
        self.last_cursor.movePosition(self.last_cursor.End)

    def update_live_response(self, text):
        """Overwrite last streamed response area with new text."""
        if hasattr(self, 'last_cursor'):
            self.response_box.setTextCursor(self.last_cursor)
            self.response_box.insertHtml(f"<pre style='white-space: pre-wrap'>{text}</pre>")
            self.response_box.moveCursor(self.response_box.textCursor().End)


    # def update_live_response(self, text):
    #     """Live streaming text (used by AI callback)."""
    #     self.response_box.setHtml(text)

    def display_message(self, text):
        """Display final markdown-rendered messages."""
        html_content = markdown.markdown(text, extensions=['fenced_code', 'tables', 'nl2br'])
        self.response_box.append(f"<div style='white-space: normal;'>{html_content}</div>")

    # Enable window dragging
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton:
            self.move(event.globalPos() - self.drag_position)
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ui = FloatingUI()
    ui.display_message("**Welcome!**\n\nThis UI now supports **Markdown** like ChatGPT.\n\n```python\nprint('Hello World')\n```")
    ui.show()
    sys.exit(app.exec_())
