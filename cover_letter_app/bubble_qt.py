from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QMimeData, QPoint, Qt, QUrl
from PySide6.QtGui import QAction, QDrag, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.exporter import build_docx_bytes, build_pdf_bytes

OUTPUT_DIR = Path(r"C:\Users\nithi\OneDrive\Documents\Resume and all")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


class DraggableFileList(QListWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSelectionMode(QListWidget.SingleSelection)
        self.setDragEnabled(True)
        self.setDragDropMode(QListWidget.DragOnly)
        self.setDefaultDropAction(Qt.CopyAction)

    def startDrag(self, supportedActions) -> None:  # type: ignore[override]
        item = self.currentItem()
        if item is None:
            return
        file_path = Path(item.data(Qt.UserRole))
        if not file_path.exists():
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(file_path))])
        mime.setText(str(file_path))
        drag.setMimeData(mime)
        drag.exec(Qt.CopyAction)


class PanelWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Cover Letter Export")
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setMinimumSize(560, 700)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        title = QLabel("Quick Cover Letter Export")
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        layout.addWidget(title)

        hint = QLabel(
            "Paste content and export instantly. Drag files directly from the library list.\n"
            "Left click bubble: open/close | Right click bubble: drag"
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.company_input = QLineEdit()
        self.company_input.setPlaceholderText("Company name (example: Canonical)")
        layout.addWidget(self.company_input)

        self.letter_text = QTextEdit()
        self.letter_text.setPlaceholderText("Paste your final cover letter text here...")
        layout.addWidget(self.letter_text, 1)

        buttons = QHBoxLayout()
        self.pdf_btn = QPushButton("Export PDF")
        self.docx_btn = QPushButton("Export DOCX")
        self.hide_btn = QPushButton("Back to Bubble")
        buttons.addWidget(self.pdf_btn)
        buttons.addWidget(self.docx_btn)
        buttons.addWidget(self.hide_btn)
        layout.addLayout(buttons)

        lib_title = QLabel("Saved Library (drag from here)")
        lib_title.setStyleSheet("font-size: 16px; font-weight: 600;")
        layout.addWidget(lib_title)

        actions = QHBoxLayout()
        self.open_folder_btn = QPushButton("Open Folder")
        self.refresh_btn = QPushButton("Refresh")
        self.delete_btn = QPushButton("Delete Selected")
        actions.addWidget(self.open_folder_btn)
        actions.addWidget(self.refresh_btn)
        actions.addWidget(self.delete_btn)
        layout.addLayout(actions)

        self.file_list = DraggableFileList()
        self.file_list.setContextMenuPolicy(Qt.CustomContextMenu)
        layout.addWidget(self.file_list, 1)

        self.pdf_btn.clicked.connect(self.export_pdf)
        self.docx_btn.clicked.connect(self.export_docx)
        self.open_folder_btn.clicked.connect(self.open_folder)
        self.refresh_btn.clicked.connect(self.refresh_library)
        self.delete_btn.clicked.connect(self.delete_selected)
        self.file_list.customContextMenuRequested.connect(self.show_context_menu)

        self.refresh_library()

    def export_pdf(self) -> None:
        text = self.letter_text.toPlainText().rstrip()
        if not text:
            QMessageBox.warning(self, "Missing content", "Paste cover letter content first.")
            return
        file_path = OUTPUT_DIR / f"{self._base_name()}.pdf"
        file_path.write_bytes(build_pdf_bytes(text))
        self.refresh_library()
        QMessageBox.information(self, "Saved", f"PDF saved:\n{file_path}")

    def export_docx(self) -> None:
        text = self.letter_text.toPlainText().rstrip()
        if not text:
            QMessageBox.warning(self, "Missing content", "Paste cover letter content first.")
            return
        file_path = OUTPUT_DIR / f"{self._base_name()}.docx"
        file_path.write_bytes(build_docx_bytes(text, "Cover Letter"))
        self.refresh_library()
        QMessageBox.information(self, "Saved", f"DOCX saved:\n{file_path}")

    def _base_name(self) -> str:
        company = self.company_input.text().strip()
        return f"{_slugify(company or 'company')}_cover_letter"

    def refresh_library(self) -> None:
        self.file_list.clear()
        files = sorted(
            [p for p in OUTPUT_DIR.glob("*") if p.suffix.lower() in {".pdf", ".docx"}],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for path in files:
            item = QListWidgetItem(path.name)
            item.setData(Qt.UserRole, str(path))
            self.file_list.addItem(item)

    def open_folder(self) -> None:
        subprocess.run(["explorer", str(OUTPUT_DIR)], check=False)

    def delete_selected(self) -> None:
        item = self.file_list.currentItem()
        if item is None:
            return
        file_path = Path(item.data(Qt.UserRole))
        confirm = QMessageBox.question(self, "Delete", f"Delete {file_path.name}?")
        if confirm == QMessageBox.Yes:
            file_path.unlink(missing_ok=True)
            self.refresh_library()

    def show_context_menu(self, position) -> None:
        item = self.file_list.itemAt(position)
        if item is None:
            return
        file_path = Path(item.data(Qt.UserRole))
        menu = QMenu(self)
        open_action = QAction("Open File Location", self)
        delete_action = QAction("Delete", self)
        menu.addAction(open_action)
        menu.addAction(delete_action)
        action = menu.exec(self.file_list.mapToGlobal(position))
        if action == open_action:
            subprocess.run(["explorer", "/select,", str(file_path)], check=False)
        elif action == delete_action:
            self.delete_selected()


class BubbleWindow(QWidget):
    def __init__(self, panel: PanelWindow) -> None:
        super().__init__()
        self.panel = panel
        self.dragging = False
        self.drag_offset = QPoint()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(74, 74)
        self.move(1240, 640)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.button = QPushButton("CL")
        self.button.setStyleSheet(
            "QPushButton {background-color: #111827; color: #f9fafb; border-radius: 37px; font-weight: 700;}"
            "QPushButton:hover {background-color: #1f2937;}"
        )
        self.button.clicked.connect(self.toggle_panel)
        self.button.installEventFilter(self)
        layout.addWidget(self.button)

    def toggle_panel(self) -> None:
        if self.panel.isVisible():
            self.panel.hide()
        else:
            self.panel.show()
            self.panel.raise_()
            self.panel.activateWindow()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.RightButton:
            self.dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self.dragging and (event.buttons() & Qt.RightButton):
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.RightButton:
            self.dragging = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def eventFilter(self, watched, event) -> bool:  # type: ignore[override]
        if watched is self.button:
            if event.type() == QEvent.MouseButtonPress and event.button() == Qt.RightButton:
                self.dragging = True
                self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            if event.type() == QEvent.MouseMove and self.dragging and (event.buttons() & Qt.RightButton):
                self.move(event.globalPosition().toPoint() - self.drag_offset)
                return True
            if event.type() == QEvent.MouseButtonRelease and event.button() == Qt.RightButton:
                self.dragging = False
                return True
        return super().eventFilter(watched, event)


def _slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value or "company"


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Cover Letter Bubble")
    icon = QIcon()
    app.setWindowIcon(icon)

    panel = PanelWindow()
    bubble = BubbleWindow(panel)
    bubble.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
